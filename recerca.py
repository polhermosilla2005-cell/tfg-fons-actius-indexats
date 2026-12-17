"""
Part de recerca (capítol 7.3 del TFG): fons actius contra alternativa indexada
en una sola categoria (Renda Variable Internacional), amb TOTS els fons de la CNMV
que existien a l'inici, inclosos els que després desapareixen.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import calculs as c

T0 = pd.Timestamp("2015-12-31")
OBS = ("2016-01-31", "2020-12-31")
COMP = ("2021-01-31", "2025-12-31")
VOCACIO = "Renta Variable Internacional"


def mostra(d, r_tots) -> pd.DataFrame:
    trim = d["trim"]
    t = trim[(trim["data"] == T0) & (trim["vocacio"] == VOCACIO) & (trim["divisa"] == "EUR")]
    f = d["fons"][["isin", "nom", "compartiment", "ultim_mes", "desaparegut"]]
    m = t.merge(f, on="isin")
    m = m[m["isin"].map(d["vl"].loc[T0]).notna()]
    m = m[~m["isin"].map(r_tots[m["isin"]].abs().max() > 0.40)]
    m = m.sort_values("patrimoni", ascending=False).drop_duplicates(["nom", "compartiment"])
    # TER mitjà de tota la vida del fons dins del període
    ter = trim[trim["isin"].isin(m["isin"])].groupby("isin")["ter"].mean()
    m["ter_mitja"] = m["isin"].map(ter)
    m["tipus"] = np.where(m["clase_fondo"].str.contains("replica", case=False, na=False), "Indexat", "Actiu")
    return m.reset_index(drop=True)


def h1(m, r_tots, d):
    """Cartera de pes igual de cada grup (fons vius cada mes), com al pilot."""
    r = r_tots.loc[OBS[0]:COMP[1]]
    series = {}
    for tipus in ["Actiu", "Indexat"]:
        isins = m.loc[m["tipus"] == tipus, "isin"]
        if len(isins):
            series[f"Fons {tipus.lower()}s espanyols ({len(isins)})"] = r[isins].mean(axis=1)
    series["ETF MSCI World (IWDA)"] = r["IWDA.AS"]
    taula, sims = {}, {}
    for nom, s in series.items():
        taula[nom] = c.indicadors(s, d["rf"])
        sims[nom] = c.simular(s, 10000, 200, 1)
        taula[nom]["Capital final (10.000 € + 200 €/mes)"] = sims[nom]["capital"].iloc[-1]
    return pd.DataFrame(taula), sims


def h2(m, r_tots, d):
    """Relació entre TER i rendibilitat neta de cada fons (tota la seva vida 2016-2025)."""
    r = r_tots.loc[OBS[0]:COMP[1]]
    m = m.copy()
    m["rend"] = [c.rend_anualitzada(r[i]) for i in m["isin"]]
    m["mesos"] = [r[i].notna().sum() for i in m["isin"]]
    v = m.dropna(subset=["rend", "ter_mitja"])
    v = v[v["mesos"] >= 24]
    pendent, ordenada = np.polyfit(v["ter_mitja"], v["rend"] * 100, 1)
    return v, pendent, ordenada


def h3(m, r_tots):
    """Experiment de selecció: el quartil superior 2016-20 es manté al quartil superior 2021-25?"""
    ro = r_tots.loc[OBS[0]:OBS[1], m["isin"]]
    rc = r_tots.loc[COMP[0]:COMP[1], m["isin"]]
    # seleccionables: fons vius el 31/12/2020 amb tot el període d'observació
    sel = ro.columns[ro.notna().sum() == len(ro)]
    rend_obs = pd.Series({i: c.rend_anualitzada(ro[i]) for i in sel})
    tall = rend_obs.quantile(0.75)
    triats = rend_obs[rend_obs >= tall].index
    # comprovació: rendibilitat 2021-25 (supervivents complets); desapareguts = no mantinguts
    complets = rc.columns[rc.notna().sum() == len(rc)]
    rend_comp = pd.Series({i: c.rend_anualitzada(rc[i]) for i in complets})
    tall_c = rend_comp.quantile(0.75)
    mantinguts = [i for i in triats if i in rend_comp.index and rend_comp[i] >= tall_c]
    desapareguts = [i for i in triats if i not in rend_comp.index]
    comuns = rend_obs.index.intersection(rend_comp.index)
    spearman = rend_obs[comuns].rank().corr(rend_comp[comuns].rank())
    resta = rend_comp.index.difference(triats)
    return {
        "Fons seleccionables (vius el 31/12/2020)": len(sel),
        "Seleccionats (quartil superior 2016-20)": len(triats),
        "Desapareixen abans del 2025": len(desapareguts),
        "Es mantenen al quartil superior 2021-25": len(mantinguts),
        "Persistència": len(mantinguts) / len(triats),
        "Esperat només per sort": 0.25,
        "Rend. 2021-25 dels seleccionats": rend_comp.reindex(triats).mean(),
        "Rend. 2021-25 de la resta": rend_comp[resta].mean(),
        "Correlació de rànquings (Spearman)": spearman,
    }, rend_obs[comuns], rend_comp[comuns], triats
