"""Carrega la base de dades preparada pels scripts etl_*.py."""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"

RV = ["Renta Variable Internacional", "Renta Variable Euro"]
RF = ["Renta Fija Euro", "Renta Fija Internacional", "Monetario", "Monetario a corto plazo"]


def carregar():
    vl = pd.read_csv(DATA / "cnmv_vl_mensual.csv.gz", index_col=0, parse_dates=True)
    fons = pd.read_csv(DATA / "cnmv_fons.csv", parse_dates=["primer_mes", "ultim_mes"])
    trim = pd.read_csv(DATA / "cnmv_trimestral.csv.gz", parse_dates=["data"])
    f_etf = DATA / "etf_preus_mensual.csv.gz"
    if not f_etf.exists():
        f_etf = DATA / "etf_preus_mensual.csv"
    etf = pd.read_csv(f_etf, index_col=0, parse_dates=True)
    etf_fons = pd.read_csv(DATA / "etf_fons.csv")
    if "isin_real" not in etf_fons:  # versió antiga de la base (7 ETF)
        etf_fons["isin_real"], etf_fons["gestora"], etf_fons["tipus"] = None, "iShares", "ETF"
    eur = pd.read_csv(DATA / "euribor3m.csv", parse_dates=["data"]).set_index("data")
    rf = eur["euribor3m"] / 100  # % anual -> tant per u
    aum = DATA / "etf_patrimoni.csv"
    etf_aum = pd.read_csv(aum, parse_dates=["data"]) if aum.exists() else None
    # fons internacionals (Luxemburg), si s'ha executat etl_fons_int.py
    if (DATA / "int_vl_mensual.csv.gz").exists():
        int_vl = pd.read_csv(DATA / "int_vl_mensual.csv.gz", index_col=0, parse_dates=True)
        int_fons = pd.read_csv(DATA / "int_fons.csv")
    else:
        int_vl, int_fons = pd.DataFrame(index=vl.index), pd.DataFrame(
            columns=["isin", "nom", "gestora", "vocacio", "ter", "tipus", "pais"])
    return {"vl": vl, "fons": fons, "trim": trim, "etf": etf, "etf_fons": etf_fons, "rf": rf,
            "int_vl": int_vl.reindex(vl.index), "int_fons": int_fons,
            "etf_aum": etf_aum}
