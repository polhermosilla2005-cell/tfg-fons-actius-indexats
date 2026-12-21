"""
Fons d'inversió internacionals (no ETF): subfons UCITS de Luxemburg en euros.

Fonts:
  - CSSF (supervisor de Luxemburg), llista pública de tots els fons, subfons i classes amb ISIN
    (OPC_FIS_SICAR_COMP_TP_TOUS_NON_FERMES.zip) i llista de subfons UCITS (UCITSidentifiers*.xlsx).
  - Yahoo Finance: cerca per ISIN, valor liquidatiu mensual i despeses corrents (TER).

Limitacions (s'expliquen a l'app i al TFG):
  - Yahoo només té l'historial d'aquests fons des de principis del 2022 (en la gran majoria).
  - Només hi ha fons oberts avui: biaix de supervivència.
  - La categoria es dedueix del nom del subfons; no hi ha el patrimoni de cada moment.

Ús:  python etl_fons_int.py  [es pot interrompre i tornar a llançar: continua on era]
Sortida (data/): int_vl_mensual.csv.gz i int_fons.csv
"""
from __future__ import annotations

import http.cookiejar
import io
import json
import re
import socket
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from etl_etf_mon import classificar

DATA = Path(__file__).parent / "data"
CACHE = DATA / "_cache_int.jsonl"
URL_CSSF = "https://www.cssf.lu/wp-content/uploads/OPC_FIS_SICAR_COMP_TP_TOUS_NON_FERMES.zip"
URL_UCITS = "https://www.cssf.lu/wp-content/uploads/UCITSidentifiers062026.xlsx"
socket.setdefaulttimeout(20)
# Per als fons (no ETF), la renda variable s'ha de veure al nom; i fora els de retorn absolut, flexibles...
NO_CLASSIFICABLE = re.compile(r"absolute|total return|target return|flexib|strateg|prudent|defensiv|aggressiv|"
                              r"dynamic allocation|patrimo|diversif|opportunistic|alternative|hedge|"
                              r"real assets|commodit|convertible|\bmixed\b|mixte|misto|profil|select\b", re.I)
ACCIONS = re.compile(r"equit|stock|aktien|actions|azion|small|mid.?cap|large.?cap|dividend|\bmsci\b|s&p|"
                     r"stoxx|nasdaq|ftse|nikkei|topix|growth|value|technolog|health|consumer|financial|energy|"
                     r"infrastructure|real estate|property|emerging|japan|china|india|america|europe|asia|"
                     r"global|world|\bus\b|usa|euroland|eurozone|germany|france|italy|spain|nordic|swiss", re.I)


def vocacio_fons(nom: str) -> str | None:
    if NO_CLASSIFICABLE.search(nom):
        return None
    v = classificar(nom, "", "EUR")
    if v and v.startswith("Renta Variable") and not ACCIONS.search(nom):
        return None
    return v


INDEXAT = re.compile(r"\bindex\b|indexed|tracker|\bmsci\b|s&p 500|stoxx|ftse (all|dev|100)|passive", re.I)

op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
op.addheaders = [("User-Agent", "Mozilla/5.0")]


def _baixa(url, nom):
    f = DATA / nom
    if not f.exists():
        f.write_bytes(op.open(url, timeout=120).read())
    return f


def candidats() -> pd.DataFrame:
    z = zipfile.ZipFile(_baixa(URL_CSSF, "_cssf_ids.zip"))
    df = pd.read_csv(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-16"), sep="\t", dtype=str)
    df.columns = [c.strip() for c in df.columns]
    df = df.apply(lambda s: s.str.strip()).iloc[1:]
    u = pd.read_excel(_baixa(URL_UCITS, "_cssf_ucits.xlsx"), dtype=str)
    u = u.iloc[:, [0, 2]].set_axis(["n", "c"], axis=1).apply(lambda s: s.str.zfill(8))
    df = df[(df["E"] == "O") & (df["DEVISECOMP"] == "EUR") & df["ISIN"].str.len().eq(12)]
    df = df.merge(u, left_on=["NNNNNNNN", "CCCCCCCC"], right_on=["n", "c"])
    df = df[df["AGREEMENTCOMP"].str[-4:].astype(int) <= 2020]  # cal historial abans del 2023
    sub = df["NOMCOMPARTIMENT"].where(~df["NOMCOMPARTIMENT"].str.contains("virtuel", case=False), "")
    df["nom_complet"] = (df["NOMOPC"] + " " + sub).str.strip()
    df["vocacio"] = [vocacio_fons(s) for s in df["nom_complet"]]
    df = df.dropna(subset=["vocacio"])
    # una classe per subfons: millor la "A" (minorista) d'acumulació
    cl = df["NOMTYPEPART"].str.upper()
    df["pref"] = (cl.str.contains(r"(?:^|\W)A(?:\W|$)|CLASS A|^A\d?[ -]") * 2
                  + cl.str.contains(r"ACC|CAP|\bC\b|-C$") * 1)
    df = df.sort_values(["pref", "ISIN"], ascending=[False, True]).drop_duplicates(["NNNNNNNN", "CCCCCCCC"])
    return df


def crumb() -> str:
    try:
        op.open("https://fc.yahoo.com", timeout=20)  # deixa la galeta de sessió (respon 404)
    except Exception:
        pass
    return op.open("https://query1.finance.yahoo.com/v1/test/getcrumb", timeout=20).read().decode()


def _json(url):
    return json.load(op.open(url, timeout=20))


def yahoo(isin: str, crumb: str) -> dict:
    q = _json(f"https://query1.finance.yahoo.com/v1/finance/search?q={isin}&quotesCount=5&newsCount=0")["quotes"]
    q = [x for x in q if x.get("quoteType") == "MUTUALFUND"]
    if not q:
        return {"isin": isin}
    sym = q[0]["symbol"]
    c = _json(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
              f"?period1=1420070400&period2=1767225600&interval=1mo")["chart"]["result"][0]
    out = {"isin": isin, "simbol": sym, "nom_yahoo": q[0].get("longname") or q[0].get("shortname"),
           "divisa": c["meta"].get("currency")}
    if c.get("timestamp"):
        adj = (c["indicators"].get("adjclose") or [{}])[0].get("adjclose") or c["indicators"]["quote"][0]["close"]
        out["preus"] = [[t + 43200, v] for t, v in zip(c["timestamp"], adj) if v is not None]
    try:
        r = _json(f"https://query2.finance.yahoo.com/v10/finance/quoteSummary/{sym}"
                  f"?modules=fundProfile&crumb={crumb}")["quoteSummary"]["result"][0]
        out["ter"] = ((r.get("fundProfile") or {}).get("feesExpensesInvestment") or {}).get(
            "annualReportExpenseRatio", {}).get("raw")
    except Exception:
        pass
    return out


def main():
    DATA.mkdir(exist_ok=True)
    cand = candidats()
    print("Subfons candidats:", len(cand), flush=True)
    fets = set()
    if CACHE.exists():
        fets = {json.loads(l)["isin"] for l in CACHE.read_text().splitlines() if l.strip()}
    cr = crumb()
    with CACHE.open("a") as fc:
        for i, isin in enumerate(cand["ISIN"]):
            if isin in fets:
                continue
            for intent in range(3):
                try:
                    fc.write(json.dumps(yahoo(isin, cr)) + "\n")
                    break
                except urllib.error.HTTPError as e:
                    if e.code != 429:
                        fc.write(json.dumps({"isin": isin}) + "\n")
                        break
                    time.sleep(30 * (intent + 1))
                except Exception:
                    time.sleep(3)
            time.sleep(0.25)
            if i % 100 == 0:
                fc.flush()
                print(f"  {i}/{len(cand)}", flush=True)

    # ---- taules finals
    reg = [json.loads(l) for l in CACHE.read_text().splitlines() if l.strip()]
    reg = [r for r in reg if r.get("preus") and r.get("divisa") == "EUR"]
    series = {}
    for r in reg:
        s = pd.Series({pd.Timestamp(t, unit="s").to_period("M").to_timestamp("M"): v for t, v in r["preus"]})
        series[r["isin"]] = s[~s.index.duplicated(keep="last")]
    vl = pd.DataFrame(series).sort_index().loc["2015-12-31":"2025-12-31"]
    vl = vl.loc[:, vl.notna().sum() >= 12]
    info = pd.DataFrame(reg).set_index("isin")
    f = cand.set_index("ISIN").loc[vl.columns]
    fons = pd.DataFrame({
        "isin": vl.columns, "nom": f["nom_complet"].values, "gestora": f["NOMOPC"].values,
        "classe": f["NOMTYPEPART"].values, "vocacio": f["vocacio"].values,
        "ter": (info.loc[vl.columns, "ter"].astype(float) * 100).round(2).values if "ter" in info else None,
        "simbol_yahoo": info.loc[vl.columns, "simbol"].values,
        "primer_mes": [vl[c].first_valid_index() for c in vl.columns], "pais": "Luxemburg"})
    fons["tipus"] = ["Fons indexat" if INDEXAT.search(n) else "Fons actiu" for n in fons["nom"]]
    vl.to_csv(DATA / "int_vl_mensual.csv.gz", float_format="%.6g")
    fons.to_csv(DATA / "int_fons.csv", index=False)
    print("Fons amb preus en EUR:", len(fons), "| amb TER:", int(fons["ter"].notna().sum()),
          "| primer mes mitjà:", pd.Series(fons["primer_mes"]).median())


if __name__ == "__main__":
    main()
