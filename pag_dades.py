"""Pàgina de dades i metodologia: d'on surten les dades i cercador de fons."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui


def pagina():
    d, _ = ui.base()
    f = d["fons"]
    ui.hero("Dades i metodologia", "D'on surten les dades i com es calcula cada resultat.",
            eyebrow="Transparència")

    n = lambda x: f"{x:,}".replace(",", ".")  # noqa: E731
    a, b, c, e = st.columns(4)
    a.metric("Fons espanyols (CNMV)", n(len(f)), f"{n(int(f['desaparegut'].sum()))} desapareguts inclosos",
             delta_color="off")
    b.metric("ETF UCITS de tot el món", n(len(d["etf_fons"])), "Xetra · Deutsche Börse", delta_color="off")
    c.metric("Fons internacionals", n(len(d["int_fons"])), "Luxemburg · des del 2022", delta_color="off")
    e.metric("Mesos de dades", len(d["vl"]), "12/2015 – 12/2025", delta_color="off")

    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("#### Fonts")
        st.markdown("- **CNMV**, fitxers oberts mensuals: valor liquidatiu, vocació, tipus de fons, "
                    "comissions, TER i patrimoni de tots els fons espanyols (12/2015 – 12/2025).\n"
                    "- **Deutsche Börse (Xetra)**, llista oficial de tots els ETF UCITS que s'hi negocien: ISIN, "
                    "gestora, despeses corrents (TER), replicació i índex. Són ETF de gestores de tot el món "
                    "que es poden comprar des d'Europa.\n"
                    "- **CSSF (supervisor de Luxemburg)**, llista pública de fons, subfons i classes UCITS amb ISIN. "
                    "Luxemburg és el país d'on surten la majoria de fons internacionals que es venen a Espanya.\n"
                    "- **Deutsche Börse, informes mensuals**: patrimoni de cada ETF a final de cada any.\n"
                    "- **Yahoo Finance**: preus mensuals en euros (ETF a Xetra i valor liquidatiu dels fons "
                    "internacionals) i despeses corrents dels fons internacionals.\n"
                    "- **Banc Central Europeu**: Euribor a 3 mesos, com a rendibilitat sense risc.")
    with b:
        st.markdown("#### Com es calcula")
        st.markdown("- Rendibilitat mensual = valor liquidatiu final / inicial − 1 (ja neta de comissions).\n"
                    "- Rendibilitat anualitzada = (∏(1 + rₜ))^(12/n) − 1.\n"
                    "- Volatilitat = desviació estàndard mensual × √12.\n"
                    "- Sharpe = (rendibilitat − Euribor) / volatilitat.\n"
                    "- Pitjor caiguda = baixada màxima des d'un màxim anterior.\n"
                    "- Les carteres es trien sense mirar el futur i incloent-hi els fons que desapareixen.")
        st.markdown("#### Limitacions")
        st.markdown("- Els ETF i els fons internacionals són els que existeixen avui: els que van tancar abans "
                    "no hi són (biaix de supervivència). Dels 1.119 ETF que es negociaven a Xetra el desembre "
                    "del 2015, només 462 hi són avui. Els fons espanyols sí que inclouen els desapareguts.\n"
                    "- Dels fons internacionals que no són ETF només hi ha preus gratuïts des del 2022: entren "
                    "a les simulacions que comencen el 2023 o més tard. Només s'hi inclouen els que tenen el "
                    "TER publicat.\n"
                    "- La categoria de cada ETF (renda variable o fixa, zona euro o internacional) es dedueix "
                    "del nom i de l'índex. S'exclouen els ETF apalancats, inversos, de matèries primeres i "
                    "de criptomonedes.")
    ui.glossari()

    st.markdown("#### Cerca un fons o un ETF")
    qr = st.text_input("Nom, gestora o ISIN", "AZVALOR")
    if qr:
        e = d["etf_fons"]
        cat = pd.concat([
            pd.DataFrame({"clau": f["isin"], "ISIN": f["isin"], "Producte": f["nom"] + " " + f["classe"].fillna(""),
                          "Tipus": "Fons espanyol", "Gestora": f["gestora"], "Categoria": f["vocacio"],
                          "TER (%)": f["ter"].round(2)}),
            pd.DataFrame({"clau": e["isin"], "ISIN": e["isin_real"].fillna(e["isin"]), "Producte": e["nom"],
                          "Tipus": e["tipus"], "Gestora": e["gestora"], "Categoria": e["vocacio"],
                          "TER (%)": e["ter"].round(2)}),
            pd.DataFrame({"clau": d["int_fons"]["isin"], "ISIN": d["int_fons"]["isin"],
                          "Producte": d["int_fons"]["nom"], "Tipus": d["int_fons"]["tipus"] + " (Luxemburg)",
                          "Gestora": d["int_fons"]["gestora"], "Categoria": d["int_fons"]["vocacio"],
                          "TER (%)": d["int_fons"]["ter"].round(2)})], ignore_index=True)
        m = (cat["Producte"].str.contains(qr, case=False, na=False, regex=False)
             | cat["ISIN"].str.contains(qr, case=False, na=False, regex=False)
             | cat["Gestora"].astype(str).str.contains(qr, case=False, na=False, regex=False))
        hits = cat[m].head(50)
        if not len(hits):
            st.info("No s'ha trobat cap fons ni ETF.")
            return
        st.dataframe(hits.drop(columns="clau"), hide_index=True, use_container_width=True)
        tria = st.selectbox("Mostra l'evolució de", hits.index, format_func=lambda i: f"{hits.at[i, 'ISIN']} · {hits.at[i, 'Producte']}")
        clau = hits.at[tria, "clau"]
        s = next(t[clau] for t in (d["vl"], d["etf"], d["int_vl"]) if clau in t).dropna()
        fig = go.Figure(go.Scatter(x=s.index, y=s, line=dict(color=ui.COLOR["jo"], width=2.5),
                                   fill="tozeroy", fillcolor="rgba(15,118,110,.07)"))
        ui.grafic(fig, 320, yaxis_title="Valor liquidatiu (€)")
