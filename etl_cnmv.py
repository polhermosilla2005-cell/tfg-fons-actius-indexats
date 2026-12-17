"""
Construeix la base de dades de fons a partir dels fitxers oberts de la CNMV.

Entrada: els ZIP mensuals de "Descarga de información individual" (un per mes).
Sortida (carpeta data/):
  - cnmv_vl_mensual.csv.gz : valor liquidatiu de l'últim dia de cada mes, per ISIN
  - cnmv_fons.csv           : una fila per ISIN (nom, gestora, vocació, TER, patrimoni...)

Ús:  python etl_cnmv.py <carpeta_amb_els_zip>
"""
import sys
import zipfile
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"


def _txt(el, tag):
    x = el.find(tag)
    return x.text.strip() if x is not None and x.text else None


def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def llegir_zip(path):
    """Retorna (mes, vl, registre, trimestral) d'un ZIP mensual."""
    path = Path(path)
    mes = path.stem  # p. ex. 2016_01
    vl, registre, trim = {}, [], []
    with zipfile.ZipFile(path) as z:
        noms = {n.upper(): n for n in z.namelist()}
        for nom_up, nom in noms.items():
            if not nom_up.endswith(".XML"):
                continue
            with z.open(nom) as f:
                if nom_up.startswith("FONDMENS"):
                    # valor liquidatiu de l'últim dia del mes amb dada
                    for _, el in ET.iterparse(f):
                        if el.tag == "Clase":
                            isin = _txt(el, "ISIN")
                            d = el.find("VLDiario")
                            if isin and d is not None:
                                ult = None
                                for c in d:
                                    v = _num(c.text)
                                    if v and v > 0:
                                        dia = int(c.tag.replace("VL_Dia", ""))
                                        if ult is None or dia > ult[0]:
                                            ult = (dia, v)
                                if ult:
                                    vl[isin] = ult[1]
                            el.clear()
                elif nom_up.startswith("FONDREGISTRO"):
                    for _, el in ET.iterparse(f):
                        if el.tag == "Entidad":
                            nom_fons = _txt(el, "Denominacion")
                            etf = _txt(el, "ETF")
                            ges = el.find("Gestora")
                            gestora = _txt(ges, "DenominacionGestora") if ges is not None else None
                            for comp in el.findall("Compartimento"):
                                nom_comp = _txt(comp, "DenominacionCompartimento")
                                for cl in comp.findall("Clase"):
                                    registre.append({
                                        "isin": _txt(cl, "ISIN"),
                                        "nom": nom_fons,
                                        "compartiment": nom_comp,
                                        "classe": _txt(cl, "DenominacionClase"),
                                        "gestora": gestora,
                                        "etf_cnmv": etf,
                                        "mes": mes,
                                    })
                            el.clear()
                elif nom_up.startswith("FONDTRIM"):
                    for _, el in ET.iterparse(f):
                        if el.tag == "Compartimento":
                            voc = _txt(el, "VocacionInversora")
                            tipus = _txt(el, "ClaseFondo")
                            for cl in el.findall("Clase"):
                                rtg = cl.find("RatioTotalGastos")
                                trim.append({
                                    "isin": _txt(cl, "ISIN"),
                                    "vocacio": voc,
                                    "clase_fondo": tipus,
                                    "divisa": _txt(cl, "CodigoDivisa"),
                                    "patrimoni": _num(_txt(cl, "Patrimonio")),
                                    "participes": _num(_txt(cl, "NumeroParticipes")),
                                    "com_gestio": _num(_txt(cl, "ComisionGestion")),
                                    "com_diposit": _num(_txt(cl, "ComisionDepositario")),
                                    "ter": _num(_txt(rtg, "RatioTotalGastos_TrimestreActual")) if rtg is not None else None,
                                    "mes": mes,
                                })
                            el.clear()
    return mes, vl, registre, trim


def main(carpeta):
    zips = sorted(Path(carpeta).glob("*.zip"))
    print(f"{len(zips)} fitxers ZIP")
    with Pool() as p:
        res = p.map(llegir_zip, zips)

    # 1) Valors liquidatius mensuals (files = mesos, columnes = ISIN)
    vl = pd.DataFrame({mes: s for mes, s, _, _ in res}).T
    vl.index = pd.to_datetime(vl.index, format="%Y_%m") + pd.offsets.MonthEnd(0)
    vl = vl.sort_index()

    # 2) Fitxa de cada ISIN: última informació disponible
    reg = pd.DataFrame([r for _, _, rr, _ in res for r in rr]).sort_values("mes")
    reg = reg.drop_duplicates("isin", keep="last").drop(columns="mes")
    tri = pd.DataFrame([r for _, _, _, tt in res for r in tt]).sort_values("mes")
    tri["vocacio"] = tri["vocacio"].str.replace("Garantáa", "Garantía")
    # La CNMV dona el ratio de despeses del trimestre: x4 = TER anual (% ),
    # p. ex. Ibercaja Bolsa Internacional 0,51 x 4 = 2,04 %, com al pilot.
    tri["ter"] = tri["ter"] * 4
    # Panell trimestral: el que se sabia de cada fons a cada data (per triar sense mirar el futur)
    DATA.mkdir(exist_ok=True)
    panell = tri[["isin", "mes", "vocacio", "clase_fondo", "divisa", "patrimoni", "ter",
                  "com_gestio", "com_diposit"]].copy()
    panell["data"] = pd.to_datetime(panell.pop("mes"), format="%Y_%m") + pd.offsets.MonthEnd(0)
    panell.to_csv(DATA / "cnmv_trimestral.csv.gz", index=False, float_format="%.6g")
    # TER mitjà de tot el període (més representatiu que l'últim trimestre)
    ter_mitja = tri.groupby("isin")["ter"].mean().rename("ter_mitja")
    tri = tri.drop_duplicates("isin", keep="last").rename(columns={"mes": "ultim_trimestre"})
    fons = reg.merge(tri, on="isin", how="outer").merge(ter_mitja, on="isin", how="left")

    # dates de la sèrie i si el fons ha desaparegut
    primer = vl.apply(lambda c: c.first_valid_index())
    ultim = vl.apply(lambda c: c.last_valid_index())
    n = vl.notna().sum()
    info = pd.DataFrame({"primer_mes": primer, "ultim_mes": ultim, "n_mesos": n})
    fons = fons.merge(info, left_on="isin", right_index=True, how="inner")
    fons["desaparegut"] = fons["ultim_mes"] < vl.index.max()

    DATA.mkdir(exist_ok=True)
    vl.to_csv(DATA / "cnmv_vl_mensual.csv.gz", float_format="%.6g")
    fons.to_csv(DATA / "cnmv_fons.csv", index=False)
    print(f"VL: {vl.shape[0]} mesos x {vl.shape[1]} classes  |  fitxes: {len(fons)}")
    print(f"desapareguts abans de {vl.index.max():%m/%Y}: {int(fons['desaparegut'].sum())}")


if __name__ == "__main__":
    main(sys.argv[1])
