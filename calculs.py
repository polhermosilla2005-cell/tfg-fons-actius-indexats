"""
Càlculs financers de l'eina. Funcions pures: reben sèries i retornen números.
Són les mateixes fórmules del pilot en Excel (capítol 7.4 del TFG).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


# ---------- indicadors ----------

def rendiments(preus: pd.Series | pd.DataFrame):
    """Rendibilitat mensual = VL final / VL anterior - 1 (ja neta de despeses del fons)."""
    return preus.pct_change(fill_method=None)


def rend_anualitzada(r: pd.Series) -> float:
    """R_a = (prod(1 + r_t))^(12/n) - 1"""
    r = r.dropna()
    if len(r) == 0:
        return np.nan
    return float(np.prod(1 + r) ** (12 / len(r)) - 1)


def volatilitat(r: pd.Series) -> float:
    """Desviació estàndard mostral dels rendiments mensuals x arrel(12)."""
    r = r.dropna()
    return float(r.std(ddof=1) * np.sqrt(12)) if len(r) > 1 else np.nan


def max_drawdown(r: pd.Series) -> float:
    """MDD = pitjor caiguda des d'un màxim anterior (valor negatiu)."""
    r = r.dropna()
    if len(r) == 0:
        return np.nan
    nivell = (1 + r).cumprod()
    nivell = pd.concat([pd.Series([1.0]), nivell.reset_index(drop=True)])
    return float((nivell / nivell.cummax() - 1).min())


def sharpe(r: pd.Series, rf_anual: pd.Series) -> float:
    """S = (R_a - R_f) / sigma, amb R_f = Euribor 3M mitjà del mateix període."""
    r = r.dropna()
    rf = float(rf_anual.reindex(r.index).mean())
    return (rend_anualitzada(r) - rf) / volatilitat(r)


def indicadors(r: pd.Series, rf_anual: pd.Series) -> dict:
    return {
        "Rendibilitat anualitzada": rend_anualitzada(r),
        "Volatilitat": volatilitat(r),
        "Sharpe": sharpe(r, rf_anual),
        "Màxim drawdown": max_drawdown(r),
    }


# ---------- carteres i simulació ----------

def rend_cartera(r_fons: pd.DataFrame, pesos: pd.Series) -> pd.Series:
    """
    Rendibilitat mensual d'una cartera reequilibrada cada mes als pesos objectiu.
    Si un fons desapareix, el seu pes es reparteix entre els que queden
    (els diners es traspassen; no es perden ni es fan desaparèixer de la mostra).
    """
    r = r_fons[pesos.index]
    w = pd.DataFrame(np.tile(pesos.values, (len(r), 1)), index=r.index, columns=r.columns)
    w = w.where(r.notna(), 0.0)
    w = w.div(w.sum(axis=1), axis=0)
    return (w * r.fillna(0)).sum(axis=1).where(w.sum(axis=1) > 0)


def simular(r: pd.Series, capital_inicial: float, aportacio: float, cada_mesos: int) -> pd.DataFrame:
    """
    Capital inicial invertit el primer dia; aportació al final de cada període
    (cada 1, 3, 6 o 12 mesos). Igual que el full Simulació del pilot.
    """
    r = r.dropna()
    capital, aportat = capital_inicial, capital_inicial
    files = [(r.index[0] - pd.offsets.MonthEnd(1), capital, aportat)]
    for i, (data, ri) in enumerate(r.items(), start=1):
        capital *= 1 + ri
        if aportacio and i % cada_mesos == 0:
            capital += aportacio
            aportat += aportacio
        files.append((data, capital, aportat))
    return pd.DataFrame(files, columns=["data", "capital", "aportat"]).set_index("data")
