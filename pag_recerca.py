"""Pàgina de recerca: hipòtesis H1-H3 del TFG amb tots els fons de la categoria."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import cartera as k
import recerca as R
import ui



@st.cache_data(show_spinner="Calculant els resultats de la recerca…")
def _resultats():
    d, r_tots = ui.base()
    m = R.mostra(d, r_tots)
    taula, sims = R.h1(m, r_tots, d)
    v, pendent, ordenada = R.h2(m, r_tots, d)
    h3, ro, rc, triats = R.h3(m, r_tots)
    return m, taula, sims, v, pendent, ordenada, h3, ro, rc, list(triats)


def _n(x, dec=2):
    return f"{x:.{dec}f}".replace(".", ",")


def pagina():
    m, taula, sims, v, pendent, ordenada, h3, ro, rc, triats = _resultats()
    act, etf = taula.columns[0], taula.columns[-1]
    gap = taula.loc["Rendibilitat anualitzada", etf] - taula.loc["Rendibilitat anualitzada", act]
    cap = "Capital final (10.000 € + 200 €/mes)"

    ui.hero("Fons actius o indexats? Què diuen les dades",
            f"{len(m)} fons espanyols de renda variable internacional (2016-2025), inclosos els "
            f"{int(m['desaparegut'].sum())} que van desaparèixer, comparats amb un ETF que copia el MSCI World.",
            eyebrow="Recerca del TFG · hipòtesis H1, H2 i H3")

    a, b, c = st.columns(3)
    a.metric("Diferència de rendibilitat anual", f"{_n(gap * 100)} punts", "a favor de l'ETF", delta_color="off")
    b.metric("Diferència de capital final", k.eur(taula.loc[cap, etf] - taula.loc[cap, act]),
             "amb 10.000 € + 200 €/mes", delta_color="off")
    c.metric("Persistència dels millors fons", k.pct(h3["Persistència"], 0), "per sort: 25 %", delta_color="off")

    ui.llegir("Aquesta pàgina respon les tres preguntes del treball amb <b>tots</b> els fons de la categoria, "
              "no amb una mostra triada. Cada gràfic té a sota una explicació de com es llegeix.",
              "Què trobaràs aquí")

    ui.seccio("Hipòtesi 1", "Els fons indexats donen més rendibilitat neta?")
    a, b = st.columns([2, 3], gap="large")
    with a:
        t = taula.astype(object)
        for f in ["Rendibilitat anualitzada", "Volatilitat", "Màxim drawdown"]:
            t.loc[f] = t.loc[f].map(k.pct)
        t.loc["Sharpe"] = t.loc["Sharpe"].map(_n)
        t.loc[cap] = t.loc[cap].map(k.eur)
        st.table(t)
    with b:
        fig = go.Figure()
        for (nom, s), col in zip(sims.items(), ["#e2725b", "#3b82c4", "#0f766e"][-len(sims):]):
            fig.add_scatter(x=s.index, y=s["capital"], name=nom, line=dict(color=col, width=2.5))
        fig.add_scatter(x=s.index, y=s["aportat"], name="Aportat", line=dict(dash="dot", color="#9aa5b1"))
        ui.grafic(fig, 360, hovermode="x unified", yaxis_tickformat=",.0f", yaxis_ticksuffix=" €")
    ui.llegir(
        "<ul><li><b>La taula</b> compara la mitjana de tots els fons actius amb l'ETF: rendibilitat anual "
        "després de comissions, quant oscil·la (volatilitat), la pitjor caiguda i la ràtio de Sharpe "
        "(rendibilitat per unitat de risc).</li>"
        "<li><b>El gràfic</b> simula una persona que posa 10.000 € el gener del 2016 i 200 € cada mes fins "
        "al desembre del 2025. Cada línia és el que tindria segons on hagués invertit; la línia de punts són "
        "els diners aportats. Com més separada està una línia de la de punts, més s'ha guanyat.</li>"
        f"<li><b>Conclusió:</b> l'ETF supera la mitjana dels fons actius en <b>{_n(gap * 100)} punts l'any</b>, "
        "amb un risc semblant.</li></ul>",
        "Com es llegeix la taula i el gràfic")

    ui.seccio("Hipòtesi 2", "Els costos expliquen part de la diferència?")
    a, b = st.columns([3, 2], gap="large")
    with a:
        fig = go.Figure()
        for desap, nom, col, simb in [(False, "Fons vius", "#0f766e", "circle"), (True, "Fons desapareguts", "#e2725b", "x")]:
            s = v[v["desaparegut"] == desap]
            fig.add_scatter(x=s["ter_mitja"], y=s["rend"] * 100, mode="markers", name=nom, text=s["nom"],
                            marker=dict(color=col, opacity=.65, symbol=simb),
                            hovertemplate="%{text}<br>TER %{x:.2f} %<br>Rendibilitat %{y:.1f} %<extra></extra>")
        xs = pd.Series([v["ter_mitja"].min(), v["ter_mitja"].max()])
        fig.add_scatter(x=xs, y=ordenada + pendent * xs, name="Tendència", line=dict(color="#1d2b36"))
        ui.grafic(fig, 400, xaxis_title="TER mitjà (% anual)", yaxis_title="Rendibilitat neta anual (%)")
    with b:
        ter_act = m.loc[m["tipus"] == "Actiu", "ter_mitja"].mean()
        st.metric("Pendent de la tendència", _n(pendent), help="Punts de rendibilitat anual per cada punt de TER")
        st.markdown(f"Cada punt més de TER s'associa a **{_n(abs(pendent))} punts "
                    f"{'menys' if pendent < 0 else 'més'}** de rendibilitat neta l'any ({len(v)} fons).")
        st.markdown(f"TER mitjà dels fons actius: **{_n(ter_act)} %**; ETF: **0,20 %**. La diferència de costos "
                    f"({_n(ter_act - 0.20)} punts) equival al **{(ter_act - 0.20) / (gap * 100):.0%}** "
                    "de la diferència de rendibilitat.")
    ui.llegir(
        "<ul><li>Cada <b>punt</b> és un fons. Cap a la dreta, més car (TER més alt); cap amunt, més rendibilitat "
        "neta. Les <b>creus taronja</b> són fons que van desaparèixer abans del 2025.</li>"
        "<li>La <b>línia de tendència</b> resumeix tots els punts. Si baixa cap a la dreta vol dir que, de mitjana, "
        "els fons més cars han donat menys rendibilitat neta.</li>"
        f"<li><b>Conclusió:</b> la línia baixa ({_n(pendent)} punts de rendibilitat per cada punt de TER). Els costos "
        "expliquen una part important de la diferència, però no tota.</li></ul>")

    ui.seccio("Hipòtesi 3", "Triar els fons pels resultats passats funciona?")
    a, b = st.columns([2, 3], gap="large")
    with a:
        st.markdown("Es trien els fons del **25 % millor el 2016-2020** i es mira si continuen al 25 % "
                    "millor el **2021-2025**. Els que desapareixen compten com a no mantinguts.")
        x = {}
        for f, val in h3.items():
            if f.startswith("Correlació"):
                x[f] = _n(val)
            elif f.startswith(("Persist", "Esperat", "Rend.")):
                x[f] = k.pct(val)
            else:
                x[f] = f"{int(val)}"
        st.table(pd.Series(x, name="Valor").to_frame())
    with b:
        es = ro.index.isin(triats)
        fig = go.Figure()
        fig.add_scatter(x=ro[~es] * 100, y=rc[~es] * 100, mode="markers", name="Resta de fons",
                        marker=dict(color="#b8c4ca"))
        fig.add_scatter(x=ro[es] * 100, y=rc[es] * 100, mode="markers", name="Seleccionats (25 % millor)",
                        marker=dict(color="#e2725b", size=9))
        ui.grafic(fig, 400, xaxis_title="Rendibilitat 2016-2020 (%)", yaxis_title="Rendibilitat 2021-2025 (%)")
    ui.llegir(
        "<ul><li>Cada <b>punt</b> és un fons que va sobreviure els deu anys. A l'eix horitzontal, com li va anar "
        "del 2016 al 2020; al vertical, del 2021 al 2025. Els <b>punts taronja</b> són el 25 % que millor ho "
        "havia fet en el primer període: els que triaria algú que mira el passat.</li>"
        "<li>Si el passat servís per triar, els punts formarien una <b>línia ascendent</b> i els taronja quedarien "
        "a dalt de tot. En canvi, estan barrejats amb la resta.</li>"
        f"<li><b>Conclusió:</b> el {k.pct(h3['Persistència'], 0)} dels millors es manté entre els millors "
        f"(per pura sort seria el 25 %) i la correlació de rànquings és "
        f"{_n(h3['Correlació de rànquings (Spearman)'])} (0 = cap relació). Haver estat dels millors no "
        "permet saber qui ho serà després.</li></ul>")
