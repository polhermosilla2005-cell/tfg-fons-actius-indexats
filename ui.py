"""Elements visuals compartits: estil, colors, targetes, taules i càrrega de dades."""
from __future__ import annotations

import html

import streamlit as st

import cartera as k
import dades

# Paleta: blau nit (marca), verd aigua (la teva cartera), blau cel (menys risc), coral (més risc)
COLOR = {"jo": "#0f766e", "menys": "#3b82c4", "mes": "#e2725b", "aportat": "#94a3b8",
         "etf": "#0f766e", "tinta": "#0f172a", "suau": "#64748b", "nit": "#0b2540"}

GLOSSARI = {
    "Rendibilitat neta": "Quant ha guanyat la cartera de mitjana cada any, després de pagar les comissions dels fons.",
    "Pitjor caiguda": "La baixada més gran des d'un màxim fins al punt més baix (màxim drawdown). "
                      "Mesura el pitjor moment que hauries viscut.",
    "Volatilitat": "Quant puja i baixa el valor de la cartera. Com més alta, més sotracs.",
    "Sharpe": "Rendibilitat obtinguda per cada unitat de risc assumit, per sobre d'un actiu sense risc "
              "(Euribor). Com més alta, millor compensat està el risc.",
    "TER": "Despeses anuals del fons (gestió, dipòsit i altres). Es resten cada dia del valor del fons.",
    "ETF": "Fons que cotitza en borsa i normalment copia un índex. Sol tenir costos molt baixos.",
    "ETF actiu": "ETF on un gestor tria els valors, com un fons actiu, però que cotitza en borsa.",
    "Fons indexat": "Fons que copia un índex en lloc d'intentar superar-lo. Costos baixos.",
    "Fons actiu": "Fons on un gestor tria els valors per intentar superar el mercat. Costos més alts.",
    "ISIN": "Codi internacional de 12 caràcters que identifica cada fons o ETF. Serveix per buscar-lo "
            "a qualsevol banc o bròquer.",
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select,
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] {font-family: 'Inter', system-ui, sans-serif !important;}
.block-container {padding-top: 4.2rem; padding-bottom: 3rem; max-width: 1180px;}
h1, h2, h3, h4 {letter-spacing: -0.02em; color: #0f172a; font-weight: 700 !important;}
[data-testid="stAppDeployButton"], [data-testid="stDecoration"], footer {display: none !important;}
header[data-testid="stHeader"] {background: rgba(255,255,255,.85); backdrop-filter: blur(10px);
       border-bottom: 1px solid #e8edf3;}

/* ---------- hero ---------- */
.hero {position: relative; overflow: hidden; border-radius: 22px; padding: 34px 38px; margin-bottom: 26px;
       color: #fff; background: radial-gradient(circle at 85% 15%, rgba(45,212,191,.35) 0, transparent 45%),
       radial-gradient(circle at 10% 110%, rgba(59,130,196,.45) 0, transparent 50%),
       linear-gradient(135deg, #0b2540 0%, #12395c 55%, #0f766e 130%);
       box-shadow: 0 18px 40px -18px rgba(11,37,64,.55);}
.hero .eyebrow {display: inline-block; font-size: .72rem; font-weight: 700; letter-spacing: .12em;
       text-transform: uppercase; color: #99f6e4; background: rgba(153,246,228,.12);
       padding: 5px 11px; border-radius: 999px; margin-bottom: 14px;}
.hero h2 {color: #fff !important; margin: 0 0 10px 0; font-size: 2.05rem; line-height: 1.15; font-weight: 800 !important;
       padding: 0 !important;}
.hero p {color: #d7e3ee; margin: 0; font-size: 1.05rem; line-height: 1.55; max-width: 840px;}
.hero p b {color: #fff;}
.hero .xifres {display: flex; flex-wrap: wrap; gap: 12px; margin-top: 24px;}
.hero .xifra {background: rgba(255,255,255,.08); border: 1px solid rgba(255,255,255,.14); border-radius: 14px;
       padding: 12px 16px; min-width: 150px;}
.hero .xifra b {display: block; font-size: 1.45rem; color: #fff; font-weight: 800;}
.hero .xifra span {font-size: .8rem; color: #b6c8d8;}

/* ---------- passos ---------- */
.passos {display: flex; align-items: center; margin: 0 0 26px 0;}
.pas {display: flex; align-items: center; gap: 10px; font-size: .88rem; color: #94a3b8; font-weight: 500;
      white-space: nowrap;}
.pas .n {width: 30px; height: 30px; border-radius: 50%; display: grid; place-items: center; font-weight: 700;
      font-size: .85rem; background: #fff; border: 2px solid #dbe3ec; color: #94a3b8;}
.pas.actiu {color: #0f172a; font-weight: 700;}
.pas.actiu .n {background: #0f766e; border-color: #0f766e; color: #fff; box-shadow: 0 0 0 5px rgba(15,118,110,.15);}
.pas.fet {color: #0f766e;}
.pas.fet .n {background: #ccfbf1; border-color: #0f766e; color: #0f766e;}
.ratlla {flex: 1; height: 2px; background: #dbe3ec; margin: 0 14px; border-radius: 2px;}
.ratlla.fet {background: #0f766e;}

/* ---------- superfícies ---------- */
[data-testid="stForm"] {background: #fff; border: 1px solid #e8edf3 !important; border-radius: 20px;
       padding: 26px 28px 18px 28px; box-shadow: 0 10px 30px -20px rgba(15,23,42,.25);}
.panell {background: #fff; border: 1px solid #e8edf3; border-radius: 20px; padding: 22px 24px;
       box-shadow: 0 10px 30px -22px rgba(15,23,42,.25); margin-bottom: 14px;}
.panell h4 {margin: 0 0 8px 0; padding: 0;}
.eyebrow-s {font-size: .72rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase;
       color: #0f766e; margin: 22px 0 2px 0;}
.titol-s {font-size: 1.45rem; font-weight: 800; color: #0f172a; letter-spacing: -.02em; margin: 0 0 14px 0;}
.mini {display: flex; gap: 14px; align-items: flex-start; padding: 12px 0; border-bottom: 1px dashed #e8edf3;}
.mini:last-child {border-bottom: 0;}
.mini .ic {flex: 0 0 40px; height: 40px; border-radius: 12px; background: #f0fdfa; display: grid;
       place-items: center; font-size: 1.2rem;}
.mini b {display: block; color: #0f172a; font-size: .95rem;}
.mini span {color: #64748b; font-size: .88rem; line-height: 1.45;}

/* ---------- botons, pestanyes, opcions ---------- */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
       border-radius: 12px; font-weight: 600; padding: .6rem 1rem;}
button[kind="primary"], button[kind="primaryFormSubmit"] {
       background: linear-gradient(135deg, #0f766e, #0d9488) !important; border: 0 !important;
       box-shadow: 0 8px 20px -10px rgba(15,118,110,.8);}
.stTabs [data-baseweb="tab-list"] {gap: 6px; background: #eef2f6; padding: 5px; border-radius: 14px;}
.stTabs [data-baseweb="tab"] {border-radius: 10px; padding: 8px 16px; height: auto;}
.stTabs [aria-selected="true"] {background: #fff; box-shadow: 0 2px 8px rgba(15,23,42,.08);}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {display: none;}
label[data-testid="stRadioOption"] {background: #f8fafc; border: 1.5px solid #e2e8f0; border-radius: 12px;
       padding: 9px 14px; margin: 0 8px 8px 0 !important; transition: all .15s;}
div[role="radiogroup"][aria-orientation="vertical"] {width: 100%; max-width: 640px;}
div[aria-orientation="vertical"] > div {width: 100%;}
div[aria-orientation="vertical"] label[data-testid="stRadioOption"] {width: 100%;}
label[data-testid="stRadioOption"]:hover {border-color: #5eead4; background: #f0fdfa;}
label[data-testid="stRadioOption"]:has(input:checked) {border-color: #0f766e; background: #f0fdfa;
       box-shadow: 0 0 0 3px rgba(15,118,110,.12);}
[data-testid="stExpander"] details {border-radius: 16px; border: 1px solid #e8edf3; background: #fff;}
[data-testid="stMetric"] {background: #fff; border: 1px solid #e8edf3; border-radius: 16px; padding: 14px 18px;}

/* ---------- indicadors i targetes ---------- */
.kpis {display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin: -6px 0 22px 0;}
.kpi {background: #fff; border: 1px solid #e8edf3; border-radius: 16px; padding: 16px 18px;
      box-shadow: 0 8px 24px -20px rgba(15,23,42,.3);}
.kpi span {font-size: .78rem; color: #64748b; font-weight: 500;}
.kpi b {display: block; font-size: 1.45rem; font-weight: 800; color: #0f172a; margin-top: 4px; letter-spacing: -.02em;}
.kpi small {color: #64748b; font-size: .78rem;}
.card {position: relative; border-radius: 20px; padding: 22px 22px 18px 22px; background: #fff;
       border: 1px solid #e8edf3; box-shadow: 0 10px 30px -22px rgba(15,23,42,.35); height: 100%; overflow: hidden;}
.card:before {content: ""; position: absolute; left: 0; right: 0; top: 0; height: 5px; background: var(--c);}
.card.jo {border: 2px solid var(--c); box-shadow: 0 18px 40px -20px rgba(15,118,110,.55);}
.card .tag {display: inline-block; font-size: .7rem; font-weight: 700; text-transform: uppercase; letter-spacing: .08em;
       color: var(--c); background: color-mix(in srgb, var(--c) 12%, white); padding: 4px 10px; border-radius: 999px;}
.card .nom {font-size: 1rem; font-weight: 600; margin: 10px 0 12px 0; color: #334155;}
.card .big {font-size: 2.1rem; font-weight: 800; color: #0f172a; line-height: 1.05; letter-spacing: -.03em;}
.card .sub {font-size: .85rem; color: #64748b; margin: 6px 0 16px 0;}
.card .grid {display: grid; grid-template-columns: 1fr 1fr; gap: 12px 14px; padding-top: 14px; border-top: 1px solid #f1f5f9;}
.card .grid span {display: block; font-size: .74rem; color: #64748b; cursor: help;
       border-bottom: 1px dotted #cbd5e1; width: fit-content;}
.card .grid b {font-size: 1.08rem; color: #0f172a;}
.positiu {color: #059669 !important; font-weight: 700;} .negatiu {color: #dc2626 !important;}
.nota {font-size: .82rem; color: #64748b;}
.rec {background: #f8fafc; border: 1px solid #e8edf3; border-left: 4px solid #0f766e; padding: 12px 16px;
      border-radius: 12px; margin-bottom: 10px; line-height: 1.5;}
.llegir {background: #f0f7ff; border: 1px solid #d6e6f7; border-radius: 14px; padding: 14px 18px;
      margin: 6px 0 14px 0; font-size: .92rem; line-height: 1.55; color: #1e3a5f;}
.llegir b.t {display: block; color: #0b2540; margin-bottom: 4px; font-size: .78rem; letter-spacing: .08em;
      text-transform: uppercase;}
.llegir ul {margin: 4px 0 0 0; padding-left: 18px;} .llegir li {margin: 2px 0;}

/* ---------- taula de composició ---------- */
.taula {width: 100%; border-collapse: separate; border-spacing: 0; font-size: .86rem; background: #fff;
      border: 1px solid #e8edf3; border-radius: 16px; overflow: hidden; margin-bottom: 8px;}
.taula th {background: #f8fafc; color: #475569; font-weight: 600; text-align: left; padding: 10px 12px;
      font-size: .72rem; text-transform: uppercase; letter-spacing: .04em; border-bottom: 1px solid #e8edf3;}
.taula td {padding: 10px 12px; border-bottom: 1px solid #f1f5f9; vertical-align: top; color: #0f172a;}
.taula tr:last-child td {border-bottom: 0;}
.taula td.n, .taula th.n {text-align: right; white-space: nowrap;}
.taula .fons b {display: block; font-weight: 600;}
.taula .fons small {color: #64748b;}
.taula code {font-size: .8rem; color: #334155; background: #f1f5f9; padding: 2px 6px; border-radius: 6px;}
.taula .bloc td {background: #f0fdfa; color: #0f766e; font-weight: 700; font-size: .76rem; letter-spacing: .04em;
      text-transform: uppercase; padding: 7px 12px;}
.taula .total td {background: #f8fafc; font-weight: 700;}
.pill {display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: .72rem; font-weight: 600; white-space: nowrap;}
.pill.ETF {background: #e0f2fe; color: #0369a1;} .pill.ind {background: #dcfce7; color: #166534;}
.pill.act {background: #fef3c7; color: #92400e;} .pill.ETFa {background: #ede9fe; color: #5b21b6;}
.barra {height: 5px; background: #eef2f6; border-radius: 6px; margin-top: 5px; width: 70px; margin-left: auto;}
.barra i {display: block; height: 5px; border-radius: 6px; background: #0f766e;}
.desap {color: #b45309; font-size: .8rem;}
@media (max-width: 800px) {.kpis {grid-template-columns: 1fr 1fr;} .hero {padding: 26px 22px;}
      .hero h2 {font-size: 1.55rem;} .pas .t {display: none;} .taula {font-size: .78rem;}}
</style>
"""


def estil():
    st.markdown(CSS, unsafe_allow_html=True)


@st.cache_resource(show_spinner="Carregant la base de dades de fons…")
def base():
    d = dades.carregar()
    return d, k.rendiments_tots(d)


def passos(actual: int, noms: list[str]):
    trossos = []
    for i, n in enumerate(noms):
        cls = "actiu" if i == actual else ("fet" if i < actual else "")
        if i:
            trossos.append(f'<div class="ratlla {"fet" if i <= actual else ""}"></div>')
        trossos.append(f'<div class="pas {cls}"><div class="n">{"✓" if i < actual else i + 1}</div>'
                       f'<span class="t">{n}</span></div>')
    st.markdown(f'<div class="passos">{"".join(trossos)}</div>', unsafe_allow_html=True)


def hero(titol: str, text: str, eyebrow: str = "", xifres: list[tuple[str, str]] | None = None):
    ey = f'<div class="eyebrow">{eyebrow}</div>' if eyebrow else ""
    xf = ""
    if xifres:
        xf = '<div class="xifres">' + "".join(
            f'<div class="xifra"><b>{v}</b><span>{e}</span></div>' for v, e in xifres) + "</div>"
    st.markdown(f'<div class="hero">{ey}<h2>{titol}</h2><p>{text}</p>{xf}</div>', unsafe_allow_html=True)


def seccio(eyebrow: str, titol: str):
    st.markdown(f'<div class="eyebrow-s">{eyebrow}</div><div class="titol-s">{titol}</div>',
                unsafe_allow_html=True)


def llegir(text: str, titol: str = "Com es llegeix aquest gràfic"):
    st.markdown(f'<div class="llegir"><b class="t">📖 {titol}</b>{text}</div>', unsafe_allow_html=True)


def kpis(items: list[tuple[str, str, str]]):
    st.markdown('<div class="kpis">' + "".join(
        f'<div class="kpi"><span>{e}</span><b>{v}</b><small>{s}</small></div>' for e, v, s in items)
        + "</div>", unsafe_allow_html=True)


def grafic(fig, height=420, **kw):
    """Aspecte comú de tots els gràfics plotly."""
    opcions = dict(template="plotly_white", height=height, separators=",.",
                   font=dict(family="Inter, system-ui, sans-serif", color="#334155", size=13),
                   paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                   margin=dict(l=10, r=10, t=10, b=10),
                   hoverlabel=dict(bgcolor="white", font_size=13, bordercolor="#e2e8f0"),
                   legend=dict(orientation="h", y=-0.18, x=0, font=dict(size=12)))
    opcions.update(kw)
    fig.update_layout(**opcions)
    fig.update_xaxes(showgrid=False, linecolor="#cbd5e1")
    fig.update_yaxes(gridcolor="#eef2f6", zeroline=False)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def targeta(etiqueta: str, color: str, nom: str, r: dict, destacada: bool) -> str:
    ind = r["ind"]
    guany = r["final"] - r["aportat"]

    def camp(nom_camp, valor, clau, cls=""):
        return f'<div><span title="{GLOSSARI[clau]}">{nom_camp}</span><b class="{cls}">{valor}</b></div>'

    return f"""
<div class="card {'jo' if destacada else ''}" style="--c:{color}">
  <div class="tag">{etiqueta}</div>
  <div class="nom">Cartera {k.FEM[nom]} · {k.PERFILS[nom]['rv']:.0%} renda variable</div>
  <div class="big">{k.eur(r['final'])}</div>
  <div class="sub"><span class="{'positiu' if guany >= 0 else 'negatiu'}">{'+' if guany >= 0 else '−'}{k.eur(abs(guany))}</span>
       sobre {k.eur(r['aportat'])} aportats</div>
  <div class="grid">
    {camp("Rendibilitat neta anual", k.pct(ind['Rendibilitat anualitzada']), "Rendibilitat neta")}
    {camp("Pitjor caiguda", k.pct(ind['Màxim drawdown']), "Pitjor caiguda", "negatiu")}
    {camp("Volatilitat", k.pct(ind['Volatilitat']), "Volatilitat")}
    {camp("Ràtio de Sharpe", f"{ind['Sharpe']:.2f}".replace('.', ','), "Sharpe")}
    {camp("Costos (TER mitjà)", f"{r['ter']:.2f} %".replace('.', ','), "TER")}
    {camp("Costos en euros", k.eur(r['cost']), "TER")}
  </div>
</div>"""


def taula_composicio(comp, capital_final: float) -> str:
    """Taula HTML amb la composició exacta d'una cartera, agrupada per blocs."""
    pill = {"ETF": "ETF", "ETF actiu": "ETFa", "Fons indexat": "ind", "Fons actiu": "act"}
    cap = ('<tr><th>Producte i gestora</th><th>ISIN</th><th>Tipus</th><th class="n">TER</th><th class="n">Pes</th>'
           '<th class="n">Invertit a l\'inici</th><th class="n">Valor al final</th>'
           '<th class="n">Rend. anual</th></tr>')
    files = []
    for bloc, g in comp.groupby("bloc", sort=False):
        files.append(f'<tr class="bloc"><td colspan="8">{bloc} · {k.pct(g["pes"].sum(), 0)} de la cartera</td></tr>')
        for _, f in g.iterrows():
            gestora = str(f["gestora"]) if str(f["tipus"]).startswith("ETF") else str(f["gestora"]).title()
            nota = ("" if f["que_passa"].startswith("Es manté")
                    else f'<br><span class="desap">⚠ {html.escape(f["que_passa"])}</span>')
            ter = f"{f['ter']:.2f} %".replace(".", ",")
            files.append(
                f'<tr><td class="fons"><b>{html.escape(f["nom_mostra"])}</b>'
                f'<small>{html.escape(gestora)}</small>{nota}</td>'
                f'<td><code>{f["isin"]}</code></td>'
                f'<td><span class="pill {pill.get(f["tipus"], "act")}">{f["tipus"]}</span></td>'
                f'<td class="n">{ter}</td>'
                f'<td class="n">{k.pct(f["pes"])}<div class="barra"><i style="width:{min(f["pes"] * 200, 100):.0f}%"></i></div></td>'
                f'<td class="n">{k.eur(f["inicial"])}</td><td class="n">{k.eur(f["final"])}</td>'
                f'<td class="n">{k.pct(f["rend"])}</td></tr>')
    files.append(f'<tr class="total"><td colspan="4">Total</td><td class="n">100 %</td>'
                 f'<td class="n">{k.eur(comp["inicial"].sum())}</td><td class="n">{k.eur(capital_final)}</td><td></td></tr>')
    return f'<table class="taula">{cap}{"".join(files)}</table>'


def glossari():
    with st.expander("📖 Què vol dir cada concepte?"):
        for t, d in GLOSSARI.items():
            st.markdown(f"**{t}.** {d}")
