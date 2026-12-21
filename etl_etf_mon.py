"""
Amplia la base d'ETF a tots els ETF UCITS que cotitzen a Xetra (Deutsche Börse).

Fonts:
  - Deutsche Börse, "Master Data" de tots els ETF i ETP de Xetra (fitxer públic i gratuït):
    ISIN, nom, gestora, despeses corrents (TER), replicació, ús dels dividends, divisa, índex.
  - Yahoo Finance: preu mensual ajustat per dividends a Xetra (en euros).

Ús:  python etl_etf_mon.py [fitxer_master.xls]
Sortida (carpeta data/): etf_preus_mensual.csv.gz i etf_fons.csv, que inclouen també els 7 ETF del pilot.

Limitació: la llista és la dels ETF que cotitzen avui. Els ETF tancats abans del 2026 no hi són
(biaix de supervivència), al contrari que els fons espanyols de la CNMV.
"""
from __future__ import annotations

import re
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

from etl_etf import ETFS, yahoo_mensual

DATA = Path(__file__).parent / "data"
socket.setdefaulttimeout(20)  # cap connexió penjada
URL_MASTER = ("https://www.cashmarket.deutsche-boerse.com/resource/blob/1553442/"
              "74d57991611e65d4b56fefdb2c872ea6/data/Master_DataSheet_Download.xls")
ISIN_PILOT = {"IWDA.AS": "IE00B4L5Y983", "SXR8.DE": "IE00B5BMR087", "IS3N.DE": "IE00BKM4GZ66",
              "EXSA.DE": "DE0002635307", "IEAG.AS": "IE00B3DKXQ41", "IEAC.AS": "IE00B3F81R35",
              "IBGS.AS": "IE00B14X4Q57"}

# ---------- classificació per paraules clau del nom i de l'índex ----------
EXCLOU = re.compile(r"leverag|\bshort\b(?! duration| term|-term| maturity| dated)|inverse|\b[2-5]x\b|"
                    r"bitcoin|crypto|ethereum|\bgold\b|silver|commodit|covered call|buffer|option income|"
                    r"options|\bvix\b|volatility futures|carbon credit", re.I)
MONETARI = re.compile(r"overnight|money market|€str|\bestr\b|cash|ultrashort|ultra short|eonia", re.I)
BONS = re.compile(r"bond|govt|government|eurogov|\bgov\b|treasury|treasuries|corp\b|corporate|aggregate|credit|"
                  r"high yield|fixed income|inflation|linker|\bgilt|bund|\boat\b|\bbtp\b|t-bill|"
                  r"floating rate|\bfrn\b|sovereign|covered|securitised|\babs\b|\bmbs\b|\btips\b|"
                  r"yield|bonos|anleihe|rentes", re.I)
MIXT = re.compile(r"multi.?asset|allocation|balanced|portfolio \d|lifestrategy|income builder|"
                  r"60/40|40/60|80/20|20/80", re.I)
ACCIONS_EURO = re.compile(r"euro stoxx|eurostoxx|\bemu\b|euro ?zone|euro area|euroland|dax|mdax|sdax|tecdax|"
                          r"cac 40|cac40|ibex|ftse mib|mib\b|aex|psi|bel 20|atx|stoxx europe|europe|"
                          r"european|\bspain\b|\bgerman|\bfrance\b|\bitaly\b|netherlands|eurozona", re.I)
FORA_EURO_BONS = re.compile(r"global|world|\busd\b|\$|\bus\b|u\.s\.|usa|america|emerging|\bem\b|china|japan|"
                            r"\buk\b|gilt|asia|treasur|\bgbp\b|sterling|\bchf\b|international|ex-euro|"
                            r"ex euro|\btips\b|australia|canada", re.I)


def classificar(nom: str, index: str, divisa: str) -> str | None:
    t = f"{nom} {index}"
    if EXCLOU.search(t) or MIXT.search(t):
        return None
    if MONETARI.search(t):
        return "Monetario" if divisa == "EUR" else None
    if BONS.search(t) and not re.search(r"equity|aktien|dividend", t, re.I):
        es_euro = (divisa == "EUR" or re.search(r"€|\beur\b|euro", t, re.I)) and not FORA_EURO_BONS.search(t)
        return "Renta Fija Euro" if es_euro else "Renta Fija Internacional"
    return "Renta Variable Euro" if ACCIONS_EURO.search(t) and not re.search(
        r"ex[- ]europe|world|global|acwi|all.world|emerging|\bem\b|middle east|eastern", t, re.I) else "Renta Variable Internacional"


def llegir_master(fitxer: str | None) -> pd.DataFrame:
    if fitxer is None:
        fitxer = DATA / "_master_xetra.xls"
        req = urllib.request.Request(URL_MASTER, headers={"User-Agent": "Mozilla/5.0"})
        fitxer.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    m = pd.read_excel(fitxer, header=None)
    fila = m.index[m.iloc[:, 0].astype(str).str.upper().eq("PRODUCT TYPE")][0]
    m.columns = [str(c).strip().lower() for c in m.iloc[fila]]
    m = m.iloc[fila + 1:].dropna(subset=["isin"])
    m = m[m["product type"].astype(str).str.contains("ETF", case=False)]
    return m


def main():
    m = llegir_master(sys.argv[1] if len(sys.argv) > 1 else None)
    m = m[~m["isin"].isin(ISIN_PILOT.values())].drop_duplicates("isin")
    m["vocacio"] = [classificar(str(n), str(i), str(c)) for n, i, c in
                    zip(m["product name"], m["benchmark"].fillna(""), m["fund currency"])]
    m["ter"] = pd.to_numeric(m["ongoing charges"], errors="coerce") * 100
    fitxa = pd.DataFrame({
        "isin": m["xetra symbol"].astype(str).str.strip() + ".DE",
        "isin_real": m["isin"], "nom": m["product name"], "vocacio": m["vocacio"], "ter": m["ter"],
        "gestora": m["product family"], "tipus": m["product type"].map(
            lambda t: "ETF actiu" if "active" in str(t).lower() else "ETF"),
        "replicacio": m["replication method"], "dividends": m["use of profits"],
        "divisa_fons": m["fund currency"], "index": m["benchmark"]})
    print("ETF a la llista:", len(fitxa), "| classificats:", fitxa["vocacio"].notna().sum())
    print(fitxa["vocacio"].value_counts(dropna=False).to_string())
    fitxa = fitxa.dropna(subset=["vocacio", "ter"])

    # preus: els 7 del pilot (mateixos símbols que abans) + la resta, des de Xetra
    pilot = pd.DataFrame(ETFS, columns=["isin", "nom", "vocacio", "ter"])
    pilot["isin_real"] = pilot["isin"].map(ISIN_PILOT)
    pilot["gestora"], pilot["tipus"] = "iShares", "ETF"
    series, errors = {}, 0
    for i, s in enumerate(list(pilot["isin"]) + list(fitxa["isin"])):
        for intent in range(3):
            try:
                series[s] = yahoo_mensual(s)
                break
            except urllib.error.HTTPError as e:
                if e.code != 429:  # 400/404: Yahoo no té aquest ETF (sovint és massa nou)
                    errors += 1
                    break
                time.sleep(5 + 10 * intent)
            except (KeyError, TypeError, IndexError):  # sense historial
                errors += 1
                break
            except Exception:  # error de xarxa: es torna a provar
                time.sleep(2 + 3 * intent)
        else:
            errors += 1
        time.sleep(0.2)
        if i % 100 == 0:
            print(f"  {i} símbols, {errors} sense dades", flush=True)
    preus = pd.concat(series, axis=1).loc["2015-12-31":"2025-12-31"]
    preus = preus.loc[:, preus.notna().sum() >= 12]  # almenys un any d'història
    fitxa = pd.concat([pilot, fitxa], ignore_index=True)
    fitxa = fitxa[fitxa["isin"].isin(preus.columns)]
    preus.to_csv(DATA / "etf_preus_mensual.csv.gz", float_format="%.6g")
    fitxa.to_csv(DATA / "etf_fons.csv", index=False)
    print("ETF amb preus:", len(fitxa), "| amb dades a 12/2015:", int(preus.iloc[0].notna().sum()))


def reclassificar():
    """Torna a classificar etf_fons.csv sense tornar a baixar els preus."""
    f = pd.read_csv(DATA / "etf_fons.csv")
    nou = [v0 if str(i).endswith((".AS",)) or i in ISIN_PILOT else classificar(str(n), str(ix) if isinstance(ix, str) else "", str(c))
           for i, n, ix, c, v0 in zip(f["isin"], f["nom"], f.get("index", ""), f.get("divisa_fons", ""), f["vocacio"])]
    print("Canvis:", sum(a != b for a, b in zip(nou, f["vocacio"])))
    f["vocacio"] = nou
    f.dropna(subset=["vocacio"]).to_csv(DATA / "etf_fons.csv", index=False)


if __name__ == "__main__":
    if "--reclassifica" in sys.argv:
        reclassificar()
    else:
        main()
