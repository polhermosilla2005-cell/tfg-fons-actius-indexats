"""Pàgina de recerca: hipòtesis H1-H3 del TFG amb tots els fons de la categoria."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import cartera as k
import recerca as R
import ui

PLANTILLA = dict(template="plotly_white", margin=dict(l=10, r=10, t=10, b=10), separators=",.")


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
            f"{int(m['desaparegut'].sum())} que van desaparèixer, comparats amb un ETF que copia el MSCI World.")

    a, b, c = st.columns(3)
    a.metric("Diferència de rendibilitat anual", f"{_n(gap * 100)} punts", "a favor de l'ETF", delta_color="off")
    b.metric("Diferència de capital final", k.eur(taula.loc[cap, etf] - taula.loc[cap, act]),
             "amb 10.000 € + 200 €/mes", delta_color="off")
    c.metric("Persistència dels millors fons", k.pct(h3["Persistència"], 0), "per sort: 25 %", delta_color="off")

    st.markdown("### H1 · Els fons indexats donen més rendibilitat neta?")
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
        for (nom, s), col in zip(sims.items(), ["#e07a5f", "#6aa9c8", "#1f6f78"][-len(sims):]):
            fig.add_scatter(x=s.index, y=s["capital"], name=nom, line=dict(color=col, width=2.5))
        fig.add_scatter(x=s.index, y=s["aportat"], name="Aportat", line=dict(dash="dot", color="#9aa5b1"))
        fig.update_layout(height=340, hovermode="x unified", yaxis_tickformat=",.0f",
                          legend=dict(orientation="h", y=-0.2), **PLANTILLA)
        st.plotly_chart(fig, use_container_width=True)
    st.success(f"L'ETF supera la mitjana dels fons actius en **{_n(gap * 100)} punts l'any**, amb un risc semblant.")

    st.markdown("### H2 · Els costos expliquen part de la diferència?")
    a, b = st.columns([3, 2], gap="large")
    with a:
        fig = go.Figure()
        for desap, nom, col, simb in [(False, "Fons vius", "#1f6f78", "circle"), (True, "Fons desapareguts", "#e07a5f", "x")]:
            s = v[v["desaparegut"] == desap]
            fig.add_scatter(x=s["ter_mitja"], y=s["rend"] * 100, mode="markers", name=nom, text=s["nom"],
                            marker=dict(color=col, opacity=.65, symbol=simb),
                            hovertemplate="%{text}<br>TER %{x:.2f} %<br>Rendibilitat %{y:.1f} %<extra></extra>")
        xs = pd.Series([v["ter_mitja"].min(), v["ter_mitja"].max()])
        fig.add_scatter(x=xs, y=ordenada + pendent * xs, name="Tendència", line=dict(color="#1d2b36"))
        fig.update_layout(height=380, xaxis_title="TER mitjà (% anual)", yaxis_title="Rendibilitat neta anual (%)",
                          **PLANTILLA)
        st.plotly_chart(fig, use_container_width=True)
    with b:
        ter_act = m.loc[m["tipus"] == "Actiu", "ter_mitja"].mean()
        st.metric("Pendent de la tendència", _n(pendent), help="Punts de rendibilitat anual per cada punt de TER")
        st.markdown(f"Cada punt més de TER s'associa a **{_n(abs(pendent))} punts "
                    f"{'menys' if pendent < 0 else 'més'}** de rendibilitat neta l'any ({len(v)} fons).")
        st.markdown(f"TER mitjà dels fons actius: **{_n(ter_act)} %**; ETF: **0,20 %**. La diferència de costos "
                    f"({_n(ter_act - 0.20)} punts) equival al **{(ter_act - 0.20) / (gap * 100):.0%}** "
                    "de la diferència de rendibilitat.")

    st.markdown("### H3 · Triar els fons pels resultats passats funciona?")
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
                        marker=dict(color="#e07a5f", size=9))
        fig.update_layout(height=380, xaxis_title="Rendibilitat 2016-2020 (%)",
                          yaxis_title="Rendibilitat 2021-2025 (%)", **PLANTILLA)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Si el passat servís per triar, els punts formarien una línia ascendent. "
                   f"Correlació de rànquings: {_n(h3['Correlació de rànquings (Spearman)'])} (0 = cap relació).")
