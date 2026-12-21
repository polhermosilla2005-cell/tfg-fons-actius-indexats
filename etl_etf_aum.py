"""
Patrimoni (AUM) de cada ETF a final d'any, dels informes mensuals de Deutsche Börse (Xetra).
Serveix per al criteri "Fons més grans" sense mirar el futur: a la data t0 es fa servir
l'últim informe de desembre disponible.

Sortida: data/etf_patrimoni.csv  (isin_real, data, patrimoni en €)
"""
from __future__ import annotations

import io
import urllib.request
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
BASE = "https://www.cashmarket.deutsche-boerse.com/resource/blob/"
INFORMES = {  # informe de desembre (o l'últim dia hàbil) de cada any
    "2015-12-31": "335740/e3e985f250debcea4db2942c4e43c216/data/20151231",
    "2016-12-31": "256064/91f221c7676ee21c850d256fa3894aa1/data/20161231",
    "2017-12-31": "260722/895207e99a10a9fea6761062dad8ee15/data/20171231",
    "2018-12-31": "1414078/968bcfe664a1af263c85261ab91e2b3b/data/20181231",
    "2019-12-31": "1732792/d4788a3a6170259a69ee4c52829de157/data/20191231",
    "2020-12-31": "2409978/1b8f858f414d009155646519618092e6/data/20201231",
    "2021-12-31": "2921870/264d66b136c5004374812a9a09815c2c/data/20211231",
    "2022-12-31": "3398894/441ee5abdd3e5bb200f77face39752b3/data/20221230",
    "2023-12-31": "3824884/cbc9f4e5283b13f44ad6a8bc620c8f3a/data/20231231",
    "2024-12-31": "4275638/d670bfd73250ac4b581e3718ffe2915a/data/20241231",
}


def llegir(contingut: bytes) -> pd.DataFrame:
    fulls = pd.read_excel(io.BytesIO(contingut), sheet_name=None, header=None)
    nom = next(n for n in fulls if "traded funds" in n.lower() and "ixlm" not in n.lower())
    x = fulls[nom]
    fila = next(i for i in range(30) if x.iloc[i].astype(str).str.upper().eq("ISIN").any())
    cap = x.iloc[fila].astype(str)
    c_isin = cap[cap.str.upper().eq("ISIN")].index[0]
    c_aum = cap[cap.str.contains("Assets under Management|AuM", case=False)].index[0]
    t = x.iloc[fila + 1:, [c_isin, c_aum]].set_axis(["isin_real", "patrimoni"], axis=1)
    t = t[t["isin_real"].astype(str).str.len().eq(12)]
    t["patrimoni"] = pd.to_numeric(t["patrimoni"], errors="coerce") * 1e6  # milions d'euros
    return t.dropna()


def main():
    files = []
    for data, ruta in INFORMES.items():
        req = urllib.request.Request(f"{BASE}{ruta}-ETF-ETP-Statistic.xlsx", headers={"User-Agent": "Mozilla/5.0"})
        t = llegir(urllib.request.urlopen(req, timeout=60).read()).assign(data=data)
        print(data, len(t), "ETF")
        files.append(t)
    pd.concat(files).drop_duplicates(["isin_real", "data"]).to_csv(DATA / "etf_patrimoni.csv", index=False)


if __name__ == "__main__":
    main()
