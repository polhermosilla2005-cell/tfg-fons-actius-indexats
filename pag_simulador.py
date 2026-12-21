"""Pàgina principal: recorregut de l'usuari en quatre passos."""
from __future__ import annotations

import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import cartera as k
import correu
import informe
import questionari as q
import ui

PASSOS = ["Benvinguda", "El teu perfil", "Preferències", "Resultats"]
PERIODES = {"Mensual": 1, "Trimestral": 3, "Semestral": 6, "Anual": 12}
CORREU_OK = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

S = st.session_state


def _anar(pas: int):
    S.pas = pas
    st.rerun()


# ------------------------------------------------------------------ 1. benvinguda
def _benvinguda(d):
    ui.hero("Descobreix quina cartera d'inversió s'ajusta a tu",
            "Respon unes preguntes i veuràs com haurien evolucionat diferents carteres de fons i ETF "
            "amb dades reals, quant t'haurien costat i quin risc hauries assumit.",
            eyebrow="Simulador de carteres · TFG",
            xifres=[(f"{len(d['fons']):,}".replace(",", "."), "classes de fons analitzades"),
                    (f"{int(d['fons']['desaparegut'].sum()):,}".replace(",", "."), "fons desapareguts inclosos"),
                    (f"{len(d['int_fons']):,}".replace(",", "."), "fons internacionals (Luxemburg)"),
                    (f"{len(d['etf_fons']):,}".replace(",", "."), "ETF UCITS de tot el món")])
    a, b = st.columns([3, 2], gap="large")
    with a:
        st.markdown("#### Comencem")
        with st.form("registre"):
            nom = st.text_input("Nom o identificador", S.get("nom", ""), placeholder="Per exemple, Laia o L.G.")
            mail = st.text_input("Correu electrònic (opcional, per rebre l'informe)", S.get("mail", ""),
                                 placeholder="nom@exemple.com")
            ok = st.checkbox("Entenc que és una eina educativa, que els resultats són històrics i que "
                             "no és assessorament financer.", S.get("accepta", False))
            if st.form_submit_button("Començar →", type="primary", use_container_width=True):
                if not nom.strip():
                    st.error("Escriu un nom o identificador.")
                elif mail.strip() and not CORREU_OK.match(mail.strip()):
                    st.error("El correu no sembla vàlid.")
                elif not ok:
                    st.error("Cal marcar la casella per continuar.")
                else:
                    S.nom, S.mail, S.accepta = nom.strip(), mail.strip(), True
                    _anar(1)
    with b:
        st.markdown("#### Com funciona")
        passos_html = "".join(
            f'<div class="mini"><div class="ic">{ic}</div><div><b>{t}</b><span>{x}</span></div></div>'
            for ic, t, x in [
                ("🧭", "El teu perfil", "5 preguntes per saber quin risc pots assumir."),
                ("⚙️", "Preferències", "Quant inverteixes, on (zona euro o internacional) i amb quins productes."),
                ("📊", "Resultats", "Tres carteres comparades, la seva composició exacta i conclusions."),
                ("📄", "Informe", "Descarrega-te'l en PDF o rep-lo per correu.")])
        st.markdown(f'<div class="panell">{passos_html}</div>', unsafe_allow_html=True)
        st.markdown('<p class="nota">🔒 Les dades que escrius només es fan servir durant aquesta '
                    "sessió per personalitzar l'informe. No es guarden enlloc.</p>", unsafe_allow_html=True)


# ------------------------------------------------------------------ 2. perfil
def _perfil():
    ui.seccio("Pas 2 de 4 · Qüestionari de risc", f"{S.nom}, quin risc estàs disposat a assumir?")
    st.caption("No hi ha respostes bones ni dolentes. Respon pensant en com ets tu.")
    with st.form("questionari"):
        resp = []
        prev = S.get("respostes", [None] * len(q.PREGUNTES))
        for i, (preg, opcions) in enumerate(q.PREGUNTES):
            resp.append(st.radio(f"**{i + 1}. {preg}**", range(len(opcions)), index=prev[i],
                                 format_func=lambda j, o=opcions: o[j], key=f"p{i}"))
        a, b = st.columns(2)
        enrere = a.form_submit_button("← Enrere", use_container_width=True)
        seguent = b.form_submit_button("Veure el meu perfil →", type="primary", use_container_width=True)
    if enrere:
        _anar(0)
    if seguent:
        if any(r is None for r in resp):
            st.error("Respon totes les preguntes.")
        else:
            S.respostes = resp
            S.punts = q.puntuacio(resp)
            S.perfil_test = S.perfil = q.perfil(S.punts)
            _anar(2)


# ------------------------------------------------------------------ 3. preferències
def _preferencies():
    p = S.perfil_test
    ui.hero(f"El teu perfil és {p.lower()}", q.DESCRIPCIO[p], eyebrow="Resultat del qüestionari",
            xifres=[(f"{S.punts} / 20", "punts al qüestionari"),
                    (k.pct(k.PERFILS[p]["rv"], 0), "renda variable (borsa)"),
                    (k.pct(1 - k.PERFILS[p]["rv"], 0), "renda fixa (bons)"),
                    (k.pct(k.PERFILS[p]["caiguda_tolerada"], 0), "caiguda que sol tolerar")])
    with st.form("prefs"):
        st.markdown("#### Quant vols invertir?")
        a, b, c = st.columns(3)
        capital = a.number_input("Capital inicial (€)", 0, 1_000_000, S.get("capital", 10_000), step=1_000)
        aport = b.number_input("Aportació periòdica (€)", 0, 100_000, S.get("aport", 200), step=50)
        periode = c.selectbox("Cada quant aportes", list(PERIODES),
                              index=list(PERIODES).index(S.get("periode", "Mensual")))
        st.markdown("#### On i com vols invertir?")
        a, b = st.columns(2)
        ambit = a.radio("Àmbit geogràfic", list(k.AMBITS), index=list(k.AMBITS).index(S.get("ambit", "Tots dos")),
                        help="Zona euro: fons i ETF de borsa europea i renda fixa en euros. Internacional: de tot el món.")
        producte = b.radio("Tipus de producte", ["Només fons", "Només ETF", "Barreja"],
                           index=["Només fons", "Només ETF", "Barreja"].index(S.get("producte", "Barreja")),
                           help=f"ETF: {ui.GLOSSARI['ETF']}")
        a, b = st.columns(2)
        n_fons = a.slider("Nombre de fons a la cartera", 2, 10, S.get("n_fons", 6))
        criteri = b.selectbox("Com es trien els fons", list(k.CRITERIS),
                              index=list(k.CRITERIS).index(S.get("criteri", "Cost més baix (TER)")))
        a, b = st.columns(2)
        any_inici = a.slider("Des de quin any vols simular?", 2016, 2024, S.get("any_inici", 2016),
                             help="La simulació fa servir dades reals fins a desembre del 2025. Els fons "
                                  "internacionals que no són ETF només tenen dades des del 2022: entren a la "
                                  "selecció si comences el 2023 o més tard.")
        perfil = b.select_slider("Perfil (pots ajustar-lo)", k.NOMS_PERFILS, value=S.get("perfil", p))
        x, y = st.columns(2)
        enrere = x.form_submit_button("← Tornar al qüestionari", use_container_width=True)
        seguent = y.form_submit_button("Calcular les meves carteres →", type="primary", use_container_width=True)
    if enrere:
        _anar(1)
    if seguent:
        S.update(capital=capital, aport=aport, periode=periode, ambit=ambit, producte=producte,
                 n_fons=n_fons, criteri=criteri, any_inici=any_inici, perfil=perfil)
        _anar(3)


# ------------------------------------------------------------------ 4. resultats
def _calcular(d, r_tots):
    t0 = pd.Timestamp(f"{S.any_inici - 1}-12-31")
    if S.criteri.startswith("Millor") and S.any_inici == 2016:
        t0 = pd.Timestamp("2016-12-31")  # calen 12 mesos d'història per mirar la rendibilitat passada
    inici = t0 + pd.offsets.MonthEnd(1)
    u = k.univers(d, r_tots, t0, S.producte, S.ambit)
    perfils = k.perfils_veins(S.perfil)
    carts, res = {}, {}
    for p in perfils:
        carts[p] = k.construir(u, p, S.n_fons, S.criteri, S.producte)
        res[p] = k.avaluar(carts[p], r_tots, d["rf"], inici, S.capital, S.aport, PERIODES[S.periode])
    alt = None
    if S.producte != "Només ETF":
        try:
            ue = k.univers(d, r_tots, t0, "Només ETF", S.ambit)
            ce = k.construir(ue, S.perfil, S.n_fons, "Cost més baix (TER)", "Només ETF")
            alt = k.avaluar(ce, r_tots, d["rf"], inici, S.capital, S.aport, PERIODES[S.periode])
            alt["cart"] = ce
        except ValueError:
            alt = None
    return {"t0": t0, "inici": inici, "per": k.periode(t0), "u": u, "perfils": perfils, "carts": carts, "res": res, "alt": alt}


def _etiqueta(p):
    i, j = k.NOMS_PERFILS.index(p), k.NOMS_PERFILS.index(S.perfil)
    if i == j:
        return "La teva cartera", ui.COLOR["jo"]
    return ("Menys risc", ui.COLOR["menys"]) if i < j else ("Més risc", ui.COLOR["mes"])


def _grafic_capital(x):
    fig = go.Figure()
    for p in x["perfils"]:
        s, (et, col) = x["res"][p]["sim"], _etiqueta(p)
        fig.add_scatter(x=s.index, y=s["capital"], name=f"{p} ({et.lower()})",
                        line=dict(color=col, width=3.5 if p == S.perfil else 2))
    s = x["res"][S.perfil]["sim"]
    fig.add_scatter(x=s.index, y=s["aportat"], name="Diners aportats", line=dict(color=ui.COLOR["aportat"], dash="dot"))
    if x["alt"] is not None:
        fig.add_scatter(x=x["alt"]["sim"].index, y=x["alt"]["sim"]["capital"], name=f"{S.perfil} només amb ETF",
                        line=dict(color=ui.COLOR["etf"], dash="dash", width=1.5))
    return fig


def _grafic_caigudes(x):
    fig = go.Figure()
    for p in x["perfils"]:
        rr = x["res"][p]["r"].dropna()
        niv = (1 + rr).cumprod()
        et, col = _etiqueta(p)
        fig.add_scatter(x=niv.index, y=(niv / niv.cummax() - 1) * 100, name=f"{p} ({et.lower()})",
                        line=dict(color=col, width=2.5 if p == S.perfil else 1.5),
                        fill="tozeroy" if p == S.perfil else None)
    return fig


def _resultats(d, r_tots):
    try:
        x = _calcular(d, r_tots)
    except ValueError as e:
        st.error(f"{e} Prova amb un altre àmbit, tipus de producte o nombre de fons.")
        if st.button("← Canviar preferències"):
            _anar(2)
        return
    res, jo, per = x["res"], x["res"][S.perfil], x["per"]
    guany = jo["final"] - jo["aportat"]
    ui.hero(f"{S.nom}, aquests són els teus resultats",
            f"{per['text']}, amb la cartera {k.FEM[S.perfil]} hauries aportat {k.eur(jo['aportat'])} "
            f"i ara tindries <b>{k.eur(jo['final'])}</b> ({'+' if guany >= 0 else '−'}{k.eur(abs(guany))}).",
            eyebrow=f"Perfil {S.perfil.lower()} · {S.ambit} · {S.producte.lower()}")
    ui.kpis([("Data d'inici", f"{per['inici']:%d/%m/%Y}", f"capital inicial: {k.eur(S.capital)}"),
             ("Data final", f"{per['fi']:%d/%m/%Y}", "últimes dades disponibles"),
             ("Temps invertit", per["durada"].split(",")[0],
              per["durada"].split(", ", 1)[1] if ", " in per["durada"] else ""),
             ("Aportacions", k.eur(S.aport), f"{S.periode.lower()} · {k.eur(jo['aportat'])} en total")])

    ui.seccio("Comparació", "La teva cartera i les dues del costat")
    cols = st.columns(len(x["perfils"]), gap="medium")
    for col, p in zip(cols, x["perfils"]):
        et, color = _etiqueta(p)
        col.markdown(ui.targeta(et, color, p, res[p], p == S.perfil), unsafe_allow_html=True)
    st.markdown(f'<p class="nota" style="margin-top:10px">Passa el ratolí per sobre de cada indicador per veure què '
                f"vol dir. {len(x['u'])} fons i ETF candidats, triats amb la informació disponible el "
                f"{x['t0']:%d/%m/%Y}.</p>", unsafe_allow_html=True)

    txt, rec = k.interpretar(S.perfil, res, x["alt"], per)
    st.write("")
    t1, t4, t2, t3 = st.tabs(["💡 Conclusions", "🧺 Composició exacta", "📈 Evolució", "📉 Risc"])
    with t1:
        a, b = st.columns(2, gap="large")
        with a:
            st.markdown("#### Què hauria passat")
            for t in txt:
                st.markdown(f"- {t}")
        with b:
            st.markdown("#### Recomanació")
            for t in rec:
                st.markdown(f'<div class="rec">{_md(t)}</div>', unsafe_allow_html=True)
            st.caption("Les conclusions surten de regles fixes aplicades als indicadors calculats.")
    with t4:
        _composicio(x)
    with t2:
        ui.grafic(_grafic_capital(x), 440, hovermode="x unified", yaxis_tickformat=",.0f",
                  yaxis_ticksuffix=" €")
        ui.llegir("Cada línia és el valor que hauria tingut cada cartera mes a mes. La <b>línia de punts</b> "
                  "són els diners que hauries posat de la teva butxaca: la distància entre una cartera i aquesta "
                  "línia és el que hauries guanyat (o perdut). La <b>línia discontínua</b> és la mateixa cartera "
                  "feta només amb ETF de cost baix, per veure l'efecte de les comissions.")
    with t3:
        ui.grafic(_grafic_caigudes(x), 380, hovermode="x unified", yaxis_ticksuffix=" %")
        ui.llegir("Mostra quant per sota del seu màxim anterior estava cada cartera a cada moment. "
                  "A 0 % la cartera és en màxims; com més avall, més gran és la pèrdua que hauries vist en "
                  "aquell moment. Es veuen les caigudes del 2020 (covid) i del 2022 (inflació i pujada de tipus).")
    ui.glossari()

    # ---- informe
    ui.seccio("Informe", "📄 Endú-te els resultats")
    prefs = {"Capital inicial": k.eur(S.capital), "Aportació": f"{k.eur(S.aport)} ({S.periode.lower()})",
             "Àmbit": S.ambit, "Producte": S.producte, "Nombre de fons": S.n_fons, "Criteri": S.criteri,
             "Període": per["curt"], "Temps invertit": per["durada"]}
    pdf = informe.crear_pdf(S.nom, S.perfil, S.perfil_test, S.punts, prefs, x, txt, rec, S.capital)
    a, b, c = st.columns(3)
    a.download_button("⬇️ Descarregar l'informe (PDF)", pdf, file_name=f"informe_inversio_{S.nom}.pdf",
                      mime="application/pdf", type="primary", use_container_width=True)
    with b:
        if S.mail and correu.configurat():
            if st.button(f"✉️ Enviar-lo a {S.mail}", use_container_width=True):
                try:
                    correu.enviar(S.mail, S.nom, pdf)
                    st.success("Informe enviat. Revisa la safata d'entrada (i el correu brossa).")
                except Exception:
                    st.error("No s'ha pogut enviar el correu. Descarrega l'informe en PDF.")
        elif S.mail:
            st.button("✉️ Enviar per correu", disabled=True, use_container_width=True,
                      help="L'enviament per correu encara no està activat en aquesta versió.")
    if c.button("↺ Canviar preferències", use_container_width=True):
        _anar(2)


def _composicio(x):
    st.markdown("Aquests són **tots els productes** de cada cartera, amb el codi ISIN per poder-los "
                "buscar a qualsevol banc, el pes, els diners que s'hi haurien posat el primer dia i el que "
                "valdrien al final.")
    opcions = [f"{p} · {_etiqueta(p)[0].lower()}" for p in x["perfils"]]
    if x["alt"] is not None:
        opcions.append(f"{S.perfil} · alternativa només amb ETF")
    tria = st.radio("Cartera", opcions, index=x["perfils"].index(S.perfil), horizontal=True,
                    label_visibility="collapsed")
    if tria.endswith("ETF"):
        cart, r = x["alt"]["cart"], x["alt"]
    else:
        p = x["perfils"][opcions.index(tria)]
        cart, r = x["carts"][p], x["res"][p]
    comp = k.composicio(cart, r, S.capital)
    st.markdown(ui.taula_composicio(comp, r["final"]), unsafe_allow_html=True)
    ui.llegir("La cartera es reequilibra cada mes perquè cada producte mantingui el seu pes. Les aportacions "
              "periòdiques es reparteixen amb els mateixos percentatges. Si un fons desapareix (fusió o "
              "liquidació), els seus diners passen a l'ETF de referència del seu bloc: iShares Core MSCI World "
              "per a la renda variable i iShares Core € Aggregate Bond per a la renda fixa. La rendibilitat "
              "anual de cada producte ja inclou aquest canvi.", "Com funciona la cartera")
    totes = []
    for p in x["perfils"]:
        c_ = k.composicio(x["carts"][p], x["res"][p], S.capital).assign(cartera=p)
        totes.append(c_)
    if x["alt"] is not None:
        totes.append(k.composicio(x["alt"]["cart"], x["alt"], S.capital).assign(cartera=f"{S.perfil} (només ETF)"))
    csv = pd.concat(totes).rename(columns={
        "nom_mostra": "producte", "ter": "ter_%", "inicial": "invertit_inici_eur",
        "final": "valor_final_eur", "rend": "rend_anual", "que_passa": "que_passa"})
    st.download_button("⬇️ Descarregar la composició de totes les carteres (CSV)",
                       csv.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name="composicio_carteres.csv", mime="text/csv")


def _md(t: str) -> str:
    """Negretes de markdown a HTML (dins dels quadres de recomanació)."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)


# ------------------------------------------------------------------ pàgina
def pagina():
    d, r_tots = ui.base()
    S.setdefault("pas", 0)
    if S.pas > 0 and not S.get("accepta"):
        S.pas = 0
    if S.pas > 1 and "perfil_test" not in S:
        S.pas = 1
    if S.pas > 2 and "capital" not in S:
        S.pas = 2
    ui.passos(S.pas, PASSOS)
    [lambda: _benvinguda(d), _perfil, _preferencies, lambda: _resultats(d, r_tots)][S.pas]()
    st.markdown('<p class="nota" style="margin-top:30px">Eina educativa elaborada per a un Treball de Fi de Grau. '
                "Resultats calculats amb dades passades: no garanteixen rendibilitats futures i no són "
                "assessorament financer.</p>", unsafe_allow_html=True)
