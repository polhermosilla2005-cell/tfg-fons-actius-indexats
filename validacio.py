"""
Validació: l'eina ha de donar els mateixos resultats que el pilot en Excel
(calculat de manera independent) i passar proves amb resposta coneguda.

Ús:  python validacio.py
"""
import numpy as np
import pandas as pd

import calculs as c
from dades import carregar

PILOT_ISIN = ["ES0147641031", "ES0138701034", "ES0114988035", "ES0115413033", "ES0175736034",
              "ES0171571039", "ES0175450032", "ES0168845032", "ES0159504036", "ES0162757035",
              "ES0125269003", "ES0128271006", "ES0180792006", "ES0157638000", "ES0173128002",
              "ES0162701009", "ES0112611001"]

# Resultats del full Resultats de "TFG Pilot ordenat.xlsx"
ESPERAT = {
    "Actius: rendibilitat anualitzada 2016-25": 0.0708741052282009,
    "Actius: volatilitat 2016-25": 0.129926189451607,
    "Actius: Sharpe 2016-25": 0.489465958813134,
    "Actius: màxim drawdown 2016-25": -0.238566951151275,
    "ETF MSCI World: rendibilitat anualitzada 2016-25": 0.113945111055086,
    "ETF MSCI World: volatilitat 2016-25": 0.129620392987855,
    "ETF MSCI World: Sharpe 2016-25": 0.822906413589928,
    "ETF MSCI World: màxim drawdown 2016-25": -0.186099841241841,
    "Actius: capital final (10.000 € + 200 €/mes)": 56652.4075257032,
    "ETF MSCI World: capital final (10.000 € + 200 €/mes)": 75125.3022400428,
}


def proves_conegudes():
    idx = pd.date_range("2016-01-31", periods=120, freq="ME")
    ok = []
    r = pd.Series(0.005, index=idx)
    ok.append(("0,5 % mensual → anualitzada", c.rend_anualitzada(r), 1.005 ** 12 - 1))
    ok.append(("Rendibilitat constant → volatilitat 0", c.volatilitat(r), 0.0))
    r2 = pd.Series([0.10, -0.50, 0.20], index=idx[:3])
    ok.append(("+10 %, -50 %, +20 % → drawdown -50 %", c.max_drawdown(r2), -0.5))
    sim = c.simular(pd.Series(0.0, index=idx), 10000, 200, 1)
    ok.append(("Rendibilitat 0 → capital = aportat (34.000 €)", sim["capital"].iloc[-1], 34000.0))
    sim = c.simular(pd.Series(0.0, index=idx), 10000, 600, 3)
    ok.append(("600 € trimestrals → 34.000 €", sim["capital"].iloc[-1], 34000.0))
    return ok


def proves_pilot():
    d = carregar()
    r = c.rendiments(d["vl"][PILOT_ISIN]).loc["2016-01-31":"2025-12-31"]
    r_act = r.mean(axis=1)  # mitjana simple dels fons vius cada mes (com el pilot)
    r_etf = c.rendiments(d["etf"]["IWDA.AS"]).loc["2016-01-31":"2025-12-31"]
    rf = d["rf"]
    obtingut = {}
    for nom, serie in [("Actius", r_act), ("ETF MSCI World", r_etf)]:
        ind = c.indicadors(serie, rf)
        obtingut[f"{nom}: rendibilitat anualitzada 2016-25"] = ind["Rendibilitat anualitzada"]
        obtingut[f"{nom}: volatilitat 2016-25"] = ind["Volatilitat"]
        obtingut[f"{nom}: Sharpe 2016-25"] = ind["Sharpe"]
        obtingut[f"{nom}: màxim drawdown 2016-25"] = ind["Màxim drawdown"]
        obtingut[f"{nom}: capital final (10.000 € + 200 €/mes)"] = c.simular(serie, 10000, 200, 1)["capital"].iloc[-1]
    return [(k, obtingut[k], v) for k, v in ESPERAT.items()]


def taula():
    files = []
    for grup, proves in [("Resposta coneguda", proves_conegudes()), ("Pilot en Excel", proves_pilot())]:
        for nom, obt, esp in proves:
            files.append({"Grup": grup, "Prova": nom, "Eina": obt, "Esperat": esp,
                          "Diferència": obt - esp,
                          "Estat": "OK" if np.isclose(obt, esp, rtol=1e-6, atol=1e-6) else "REVISAR"})
    return pd.DataFrame(files)


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    t = taula()
    print(t.to_string(index=False, float_format=lambda x: f"{x:,.6f}"))
    print(f"\n{(t.Estat == 'OK').sum()} de {len(t)} proves OK")
