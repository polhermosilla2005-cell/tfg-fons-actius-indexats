"""Pàgina de dades i metodologia: d'on surten les dades i cercador de fons."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

import ui


def pagina():
    d, _ = ui.base()
    f = d["fons"]
    ui.hero("Dades i metodologia", "D'on surten les dades i com es calcula cada resultat.")

    a, b, c, e = st.columns(4)
    a.metric("Classes de fons (CNMV)", f"{len(f):,}".replace(",", "."))
    b.metric("Fons desapareguts inclosos", f"{int(f['desaparegut'].sum()):,}".replace(",", "."))
    c.metric("Mesos de dades", len(d["vl"]))
    e.metric("ETF UCITS", len(d["etf_fons"]))

    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("#### Fonts")
        st.markdown("- **CNMV**, fitxers oberts mensuals: valor liquidatiu, vocació, tipus de fons, "
                    "comissions, TER i patrimoni de tots els fons espanyols (12/2015 – 12/2025).\n"
                    "- **Yahoo Finance**: preus mensuals ajustats per dividends dels ETF UCITS.\n"
                    "- **Banc Central Europeu**: Euribor a 3 mesos, com a rendibilitat sense risc.")
    with b:
        st.markdown("#### Com es calcula")
        st.markdown("- Rendibilitat mensual = valor liquidatiu final / inicial − 1 (ja neta de comissions).\n"
                    "- Rendibilitat anualitzada = (∏(1 + rₜ))^(12/n) − 1.\n"
                    "- Volatilitat = desviació estàndard mensual × √12.\n"
                    "- Sharpe = (rendibilitat − Euribor) / volatilitat.\n"
                    "- Pitjor caiguda = baixada màxima des d'un màxim anterior.\n"
                    "- Les carteres es trien sense mirar el futur i incloent-hi els fons que desapareixen.")
    ui.glossari()

    st.markdown("#### Cerca un fons")
    qr = st.text_input("Nom o ISIN", "AZVALOR")
    if qr:
        hits = f[f["nom"].str.contains(qr, case=False, na=False) | f["isin"].str.contains(qr, case=False, na=False)]
        if not len(hits):
            st.info("No s'ha trobat cap fons.")
            return
        h = hits[["isin", "nom", "classe", "gestora", "vocacio", "ter", "primer_mes", "ultim_mes", "desaparegut"]].head(30).copy()
        h["primer_mes"], h["ultim_mes"] = h["primer_mes"].dt.strftime("%m/%Y"), h["ultim_mes"].dt.strftime("%m/%Y")
        h["desaparegut"] = h["desaparegut"].map({True: "Sí", False: "No"})
        h.columns = ["ISIN", "Fons", "Classe", "Gestora", "Vocació", "TER (%)", "Primera dada", "Última dada", "Desaparegut"]
        st.dataframe(h, hide_index=True, use_container_width=True)
        tria = st.selectbox("Mostra l'evolució de", hits["isin"] + " · " + hits["nom"] + " · " + hits["classe"].fillna(""))
        s = d["vl"][tria.split(" · ")[0]].dropna()
        fig = go.Figure(go.Scatter(x=s.index, y=s, line=dict(color="#1f6f78", width=2)))
        fig.update_layout(template="plotly_white", height=320, yaxis_title="Valor liquidatiu (€)",
                          margin=dict(l=10, r=10, t=10, b=10), separators=",.")
        st.plotly_chart(fig, use_container_width=True)
