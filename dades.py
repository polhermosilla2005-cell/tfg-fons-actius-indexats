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
    etf = pd.read_csv(DATA / "etf_preus_mensual.csv", index_col=0, parse_dates=True)
    etf_fons = pd.read_csv(DATA / "etf_fons.csv")
    eur = pd.read_csv(DATA / "euribor3m.csv", parse_dates=["data"]).set_index("data")
    rf = eur["euribor3m"] / 100  # % anual -> tant per u
    return {"vl": vl, "fons": fons, "trim": trim, "etf": etf, "etf_fons": etf_fons, "rf": rf}
