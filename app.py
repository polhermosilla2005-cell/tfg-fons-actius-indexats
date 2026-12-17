"""
Prototip de l'eina del TFG: simulador de carteres de fons i ETF amb dades reals.
Execució:  streamlit run app.py
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import calculs as c
import cartera as k
import dades
import recerca as R
import validacio

st.set_page_config(page_title="TFG · Fons actius o indexats?", page_icon="📈", layout="wide")

COLORS = {"menys": "#2a9d8f", "jo": "#264653", "mes": "#e76f51", "aportat": "#9aa0a6"}
PERIODES = {"Mensual": 1, "Trimestral": 3, "Semestral": 6, "Anual": 12}


@st.cache_data(show_spinner="Carregant la base de dades…")
def base():
    d = dades.carregar()
    return d, k.rendiments_tots(d)


d, r_tots = base()

st.title("📈 Fons actius o indexats? Simulador de carteres")
st.caption("Prototip de l'eina del TFG · Dades reals de la CNMV (2015-2025) i ETF UCITS · "
           "Eina educativa: no és assessorament financer.")

tab1, tab2, tab3, tab4 = st.tabs(["🧮 La meva cartera", "🔬 Recerca (H1-H3)", "✅ Validació", "🗂️ Base de dades"])

# ------------------------------------------------------------------ 1. simulador
with st.sidebar:
    st.header("Les teves dades")
    capital = st.number_input("Capital inicial (€)", 0, 1_000_000, 10_000, step=1_000)
    aportacio = st.number_input("Aportació periòdica (€)", 0, 100_000, 200, step=50)
    periode = st.selectbox("Cada quant aportes", list(PERIODES))
    perfil = st.select_slider("Perfil de risc", k.NOMS_PERFILS, value="Equilibrat")
    n_fons = st.slider("Nombre de fons a la cartera", 2, 10, 6)
    producte = st.radio("Tipus de producte", ["Només fons", "Només ETF", "Barreja"], index=2)
    criteri = st.selectbox("Com es trien els fons", list(k.CRITERIS))
    any_inici = st.slider("Any d'inici de la inversió", 2016, 2023, 2016)
    st.caption(f"Perfil {perfil.lower()}: {k.PERFILS[perfil]['rv']:.0%} renda variable, "
               f"{1 - k.PERFILS[perfil]['rv']:.0%} renda fixa.")

t0 = pd.Timestamp(f"{any_inici - 1}-12-31")
inici = t0 + pd.offsets.MonthEnd(1)
if criteri.startswith("Millor") and any_inici == 2016:
    st.sidebar.warning("Per triar per rendibilitat passada calen 12 mesos previs: començo el 2017.")
    t0, inici = pd.Timestamp("2016-12-31"), pd.Timestamp("2017-01-31")

with tab1:
    u = k.univers(d, r_tots, t0, producte)
    perfils = k.perfils_veins(perfil)
    carts, res = {}, {}
    for p in perfils:
        carts[p] = k.construir(u, p, n_fons, criteri, producte)
        res[p] = k.avaluar(carts[p], r_tots, d["rf"], inici, capital, aportacio, PERIODES[periode])
    alt = None
    if producte != "Només ETF":
        u_etf = k.univers(d, r_tots, t0, "Només ETF")
        c_etf = k.construir(u_etf, perfil, n_fons, "Cost més baix (TER)", "Només ETF")
        alt = k.avaluar(c_etf, r_tots, d["rf"], inici, capital, aportacio, PERIODES[periode])

    def color(p):
        i, j = k.NOMS_PERFILS.index(p), k.NOMS_PERFILS.index(perfil)
        return COLORS["jo"] if i == j else (COLORS["menys"] if i < j else COLORS["mes"])

    def etiqueta(p):
        i, j = k.NOMS_PERFILS.index(p), k.NOMS_PERFILS.index(perfil)
        return f"{p} (el teu perfil)" if i == j else (f"{p} (menys risc)" if i < j else f"{p} (més risc)")

    st.subheader(f"Carteres possibles · {inici:%m/%Y} – 12/2025")
    st.caption(f"{len(u)} fons i ETF candidats a {t0:%m/%Y}, triats amb la informació d'aquell moment "
               "(sense mirar el futur). Si un fons desapareix, els diners es traspassen a l'ETF de referència del seu bloc "
               "(MSCI World per a renda variable, € Aggregate Bond per a renda fixa).")

    cols = st.columns(len(perfils))
    for col, p in zip(cols, perfils):
        r = res[p]
        with col:
            st.markdown(f"**{etiqueta(p)}**")
            st.metric("Capital final", k.eur(r["final"]), f"{k.eur(r['final'] - r['aportat'])} de guany")
            a, b = st.columns(2)
            a.metric("Rendibilitat neta", k.pct(r["ind"]["Rendibilitat anualitzada"]))
            b.metric("Pitjor caiguda", k.pct(r["ind"]["Màxim drawdown"]))
            a.metric("Volatilitat", k.pct(r["ind"]["Volatilitat"]))
            b.metric("Sharpe", f"{r['ind']['Sharpe']:.2f}".replace(".", ","))
            st.caption(f"TER mitjà {r['ter']:.2f} % · costos ≈ {k.eur(r['cost'])}".replace(".", ",", 1))

    g1, g2 = st.columns([3, 2])
    with g1:
        fig = go.Figure()
        for p in perfils:
            s = res[p]["sim"]
            fig.add_scatter(x=s.index, y=s["capital"], name=etiqueta(p), line=dict(color=color(p), width=3 if p == perfil else 2))
        s = res[perfil]["sim"]
        fig.add_scatter(x=s.index, y=s["aportat"], name="Diners aportats", line=dict(color=COLORS["aportat"], dash="dot"))
        if alt is not None:
            fig.add_scatter(x=alt["sim"].index, y=alt["sim"]["capital"], name=f"{perfil}: només ETF",
                            line=dict(color=COLORS["jo"], dash="dash", width=1.5))
        fig.update_layout(title="Evolució del capital", yaxis_title="€", height=420, legend=dict(orientation="h", y=-0.2),
                          margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig, use_container_width=True)
    with g2:
        fig = go.Figure()
        for p in perfils:
            rr = res[p]["r"].dropna()
            niv = (1 + rr).cumprod()
            fig.add_scatter(x=niv.index, y=(niv / niv.cummax() - 1) * 100, name=etiqueta(p),
                            line=dict(color=color(p)), fill="tozeroy" if p == perfil else None)
        fig.update_layout(title="Caigudes des del màxim (%)", height=420, showlegend=False,
                          margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig, use_container_width=True)

    i1, i2 = st.columns(2)
    txt, rec = k.interpretar(perfil, res, alt)
    with i1:
        st.subheader("Interpretació")
        for t in txt:
            st.markdown(f"- {t}")
    with i2:
        st.subheader("Recomanació")
        for t in rec:
            st.markdown(t)
        st.caption("Frases generades amb regles fixes a partir dels indicadors calculats (no amb IA).")

    st.subheader("Composició de les carteres")
    for p in perfils:
        with st.expander(etiqueta(p), expanded=(p == perfil)):
            t = carts[p][["nom_mostra", "tipus", "bloc", "vocacio", "ter", "estat", "pes"]].copy()
            t.columns = ["Fons", "Tipus", "Bloc", "Vocació", "TER (%)", "Estat", "Pes"]
            t["Pes"] = (t["Pes"] * 100).round(1).astype(str) + " %"
            t["TER (%)"] = t["TER (%)"].round(2)
            st.dataframe(t, hide_index=True, use_container_width=True)

# ------------------------------------------------------------------ 2. recerca
with tab2:
    st.subheader("Fons actius espanyols contra l'alternativa indexada · Renda Variable Internacional, 2016-2025")
    m = R.mostra(d, r_tots)
    st.caption(f"Mostra: **{len(m)} fons** de la CNMV amb vocació Renda Variable Internacional el 31/12/2015 "
               f"(una classe per fons), **inclosos els {int(m['desaparegut'].sum())} que desapareixen** després. "
               "Alternativa passiva: ETF iShares Core MSCI World (TER 0,20 %).")
    taula, sims = R.h1(m, r_tots, d)

    st.markdown("#### H1 · Rendibilitat neta")
    a, b = st.columns([2, 3])
    with a:
        mostra_t = taula.astype(object)  # hi posarem text (p. ex. "6,3 %")
        for f in ["Rendibilitat anualitzada", "Volatilitat", "Màxim drawdown"]:
            mostra_t.loc[f] = mostra_t.loc[f].map(k.pct)
        mostra_t.loc["Sharpe"] = mostra_t.loc["Sharpe"].map(lambda x: f"{x:.2f}".replace(".", ","))
        mostra_t.loc["Capital final (10.000 € + 200 €/mes)"] = mostra_t.loc["Capital final (10.000 € + 200 €/mes)"].map(k.eur)
        st.table(mostra_t)
        act, etf = taula.columns[0], taula.columns[-1]
        gap = taula.loc["Rendibilitat anualitzada", etf] - taula.loc["Rendibilitat anualitzada", act]
        st.success(f"L'ETF supera la mitjana dels fons actius en **{gap * 100:.2f} punts l'any**. ".replace(".", ",", 1)
                   + f"Amb 10.000 € + 200 €/mes, la diferència final és de "
                   f"**{k.eur(taula.loc['Capital final (10.000 € + 200 €/mes)', etf] - taula.loc['Capital final (10.000 € + 200 €/mes)', act])}**.")
    with b:
        fig = go.Figure()
        for nom, s in sims.items():
            fig.add_scatter(x=s.index, y=s["capital"], name=nom)
        fig.add_scatter(x=s.index, y=s["aportat"], name="Aportat", line=dict(dash="dot", color="#9aa0a6"))
        fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### H2 · Els costos expliquen part de la diferència?")
    v, pendent, ordenada = R.h2(m, r_tots, d)
    a, b = st.columns([3, 2])
    with a:
        fig = go.Figure()
        viu = v[~v["desaparegut"]]
        mort = v[v["desaparegut"]]
        fig.add_scatter(x=viu["ter_mitja"], y=viu["rend"] * 100, mode="markers", name="Fons vius",
                        text=viu["nom"], marker=dict(color="#264653", opacity=0.6))
        fig.add_scatter(x=mort["ter_mitja"], y=mort["rend"] * 100, mode="markers", name="Fons desapareguts",
                        text=mort["nom"], marker=dict(color="#e76f51", opacity=0.6, symbol="x"))
        xs = pd.Series([v["ter_mitja"].min(), v["ter_mitja"].max()])
        fig.add_scatter(x=xs, y=ordenada + pendent * xs, name="Recta de regressió", line=dict(color="black"))
        fig.update_layout(xaxis_title="TER mitjà (% anual)", yaxis_title="Rendibilitat neta anualitzada (%)",
                          height=380, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)
    with b:
        st.metric("Pendent de la regressió", f"{pendent:.2f}".replace(".", ","),
                  help="Punts de rendibilitat anual per cada punt de TER")
        st.write(f"Cada punt més de TER s'associa a **{abs(pendent):.2f} punts {'menys' if pendent < 0 else 'més'}** "
                 f"de rendibilitat neta l'any ({len(v)} fons amb almenys 24 mesos de dades).".replace(".", ",", 1))
        ter_act = m.loc[m["tipus"] == "Actiu", "ter_mitja"].mean()
        st.write(f"TER mitjà dels actius: **{ter_act:.2f} %** · ETF: **0,20 %**. ".replace(".", ",", 1)
                 + f"La diferència de costos ({ter_act - 0.20:.2f} punts) explica ".replace(".", ",")
                 + f"aproximadament el **{(ter_act - 0.20) / (gap * 100):.0%}** de la diferència de rendibilitat.")

    st.markdown("#### H3 · Experiment de selecció: triar pels resultats passats funciona?")
    h3, ro, rc, triats = R.h3(m, r_tots)
    a, b = st.columns([2, 3])
    with a:
        st.write("Es trien els fons del **quartil superior el 2016-2020** (observació) i es mira si "
                 "segueixen al quartil superior el **2021-2025** (comprovació). Els que desapareixen compten com a no mantinguts.")
        x = {}
        for f, v in h3.items():
            if f.startswith("Correlació"):
                x[f] = f"{v:.2f}".replace(".", ",")
            elif f.startswith(("Persist", "Esperat", "Rend.")):
                x[f] = k.pct(v)
            else:
                x[f] = f"{int(v)}"
        st.table(pd.Series(x, name="Valor").to_frame())
    with b:
        fig = go.Figure()
        es_triat = ro.index.isin(triats)
        fig.add_scatter(x=ro[~es_triat] * 100, y=rc[~es_triat] * 100, mode="markers", name="Resta de fons",
                        marker=dict(color="#9aa0a6"))
        fig.add_scatter(x=ro[es_triat] * 100, y=rc[es_triat] * 100, mode="markers", name="Seleccionats",
                        marker=dict(color="#e76f51", size=9))
        fig.update_layout(xaxis_title="Rendibilitat 2016-2020 (%)", yaxis_title="Rendibilitat 2021-2025 (%)",
                          height=380, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)
        rho = f"{h3['Correlació de rànquings (Spearman)']:.2f}".replace(".", ",")
        st.caption("Si triar pel passat funcionés, els punts formarien una línia ascendent. "
                   f"Correlació de rànquings: {rho} (0 = cap relació).")

# ------------------------------------------------------------------ 3. validació
with tab3:
    st.subheader("L'eina dona els mateixos resultats que el pilot en Excel?")
    st.write("Es recalcula el pilot (17 fons, 2016-2025) amb el codi de l'eina i es compara amb les xifres "
             "del full Excel, calculades de manera independent. També es fan proves amb resposta coneguda.")
    t = validacio.taula()
    st.metric("Proves superades", f"{(t['Estat'] == 'OK').sum()} de {len(t)}")
    st.dataframe(t.style.format({"Eina": "{:,.6f}", "Esperat": "{:,.6f}", "Diferència": "{:.2e}"}),
                 hide_index=True, use_container_width=True)

# ------------------------------------------------------------------ 4. base de dades
with tab4:
    f = d["fons"]
    a, b, cc, dd = st.columns(4)
    a.metric("Classes de fons CNMV", f"{len(f):,}".replace(",", "."))
    b.metric("Desapareguts 2016-2025", f"{int(f['desaparegut'].sum()):,}".replace(",", "."))
    cc.metric("Mesos de dades", len(d["vl"]))
    dd.metric("ETF (Yahoo Finance)", len(d["etf_fons"]))
    st.write("**Fonts:** CNMV, fitxers oberts mensuals (valor liquidatiu, vocació, comissions, TER, patrimoni) · "
             "Yahoo Finance (preus ajustats dels ETF) · BCE (Euribor 3M, tipus sense risc).")
    st.dataframe(f["vocacio"].value_counts().rename("Classes").to_frame(), use_container_width=True)
    q = st.text_input("Cerca un fons (nom o ISIN)", "AZVALOR")
    if q:
        hits = f[f["nom"].str.contains(q, case=False, na=False) | f["isin"].str.contains(q, case=False, na=False)]
        h = hits[["isin", "nom", "classe", "gestora", "vocacio", "ter", "primer_mes", "ultim_mes", "desaparegut"]].head(30).copy()
        h["primer_mes"], h["ultim_mes"] = h["primer_mes"].dt.strftime("%m/%Y"), h["ultim_mes"].dt.strftime("%m/%Y")
        h["desaparegut"] = h["desaparegut"].map({True: "Sí", False: "No"})
        h.columns = ["ISIN", "Fons", "Classe", "Gestora", "Vocació", "TER (%)", "Primera dada", "Última dada", "Desaparegut"]
        st.dataframe(h, hide_index=True, use_container_width=True)
        if len(hits):
            tria = st.selectbox("Mostra el valor liquidatiu de", hits["isin"] + " · " + hits["nom"] + " · " + hits["classe"].fillna(""))
            isin = tria.split(" · ")[0]
            st.line_chart(d["vl"][isin].dropna())
