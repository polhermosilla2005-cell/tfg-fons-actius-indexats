"""
Descarrega preus mensuals d'ETF UCITS cotitzats en euros (Yahoo Finance)
i treu l'Euribor 3M i la sèrie de referència del pilot.

Sortida (carpeta data/):
  - etf_preus_mensual.csv : preu ajustat per dividends, final de mes
  - etf_fons.csv          : fitxa de cada ETF (nom, categoria, TER)
  - euribor3m.csv         : Euribor 3M mitjà mensual (% anual), del pilot (font BCE)
"""
import json
import urllib.request
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
PILOT = Path(__file__).parent.parent / "TFG Pilot ordenat.xlsx"

# símbol, nom, categoria (equivalent a la vocació CNMV), TER (% anual)
ETFS = [
    ("IWDA.AS", "iShares Core MSCI World UCITS ETF (Acc)", "Renta Variable Internacional", 0.20),
    ("SXR8.DE", "iShares Core S&P 500 UCITS ETF (Acc)", "Renta Variable Internacional", 0.07),
    ("IS3N.DE", "iShares Core MSCI EM IMI UCITS ETF (Acc)", "Renta Variable Internacional", 0.18),
    ("EXSA.DE", "iShares STOXX Europe 600 UCITS ETF (Dist)", "Renta Variable Euro", 0.20),
    ("IEAG.AS", "iShares Core € Aggregate Bond UCITS ETF (Dist)", "Renta Fija Euro", 0.09),
    ("IEAC.AS", "iShares Core € Corp Bond UCITS ETF (Dist)", "Renta Fija Euro", 0.09),
    ("IBGS.AS", "iShares € Govt Bond 1-3yr UCITS ETF (Dist)", "Renta Fija Euro", 0.15),
]


def yahoo_mensual(simbol, inici="2015-11-15", fi="2026-01-01"):
    p1 = int(pd.Timestamp(inici).timestamp())
    p2 = int(pd.Timestamp(fi).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{simbol}"
           f"?period1={p1}&period2={p2}&interval=1mo&events=div")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    r = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
    # +12 h: el segell és l'inici del mes en hora local (23:00 UTC del mes anterior)
    dates = pd.to_datetime([t + 43200 for t in r["timestamp"]], unit="s")
    dates = dates.to_period("M").to_timestamp("M")
    adj = r["indicators"]["adjclose"][0]["adjclose"]
    s = pd.Series(adj, index=dates, name=simbol).dropna()
    return s[~s.index.duplicated(keep="last")]


def main():
    DATA.mkdir(exist_ok=True)
    preus = pd.concat([yahoo_mensual(s) for s, *_ in ETFS], axis=1)
    preus = preus.loc["2015-12-31":"2025-12-31"]
    preus.to_csv(DATA / "etf_preus_mensual.csv", float_format="%.6g")
    pd.DataFrame(ETFS, columns=["isin", "nom", "vocacio", "ter"]).to_csv(
        DATA / "etf_fons.csv", index=False)

    # Euribor 3M (mitjana mensual, % anual) i referència del pilot
    dades = pd.read_excel(PILOT, sheet_name="Dades", header=None, skiprows=5)
    dades = dades.iloc[:, :3].dropna(subset=[0])
    dades.columns = ["data", "index_pilot", "euribor3m"]
    dades["data"] = pd.to_datetime(dades["data"]) + pd.offsets.MonthEnd(0)
    dades.to_csv(DATA / "euribor3m.csv", index=False)
    print(preus.notna().sum().to_string())
    print(dades.head(3).to_string())


if __name__ == "__main__":
    main()
