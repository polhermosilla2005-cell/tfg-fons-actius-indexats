"""Elements visuals compartits: estil, colors, targetes i càrrega de dades."""
from __future__ import annotations

import streamlit as st

import cartera as k
import dades

COLOR = {"jo": "#1f6f78", "menys": "#6aa9c8", "mes": "#e07a5f", "aportat": "#9aa5b1", "etf": "#1f6f78"}

GLOSSARI = {
    "Rendibilitat neta": "Quant ha guanyat la cartera de mitjana cada any, després de pagar les comissions dels fons.",
    "Pitjor caiguda": "La baixada més gran des d'un màxim fins al punt més baix (màxim drawdown). "
                      "Mesura el pitjor moment que hauries viscut.",
    "Volatilitat": "Quant puja i baixa el valor de la cartera. Com més alta, més sotracs.",
    "Sharpe": "Rendibilitat obtinguda per cada unitat de risc assumit, per sobre d'un actiu sense risc "
              "(Euribor). Com més alta, millor compensat està el risc.",
    "TER": "Despeses anuals del fons (gestió, dipòsit i altres). Es resten cada dia del valor del fons.",
    "ETF": "Fons que cotitza en borsa i normalment copia un índex. Sol tenir costos molt baixos.",
    "Fons indexat": "Fons que copia un índex en lloc d'intentar superar-lo. Costos baixos.",
    "Fons actiu": "Fons on un gestor tria els valors per intentar superar el mercat. Costos més alts.",
}

CSS = """
<style>
.block-container {padding-top: 3.6rem; max-width: 1150px;}
h1, h2, h3 {letter-spacing: -0.01em;}
.hero {background: linear-gradient(135deg, #1f6f78 0%, #2c8c8f 100%); color: white;
       border-radius: 18px; padding: 26px 30px; margin-bottom: 18px;}
.hero h2 {color: white; margin: 0 0 6px 0; font-size: 1.7rem;}
.hero p {color: #e6f2f2; margin: 0; font-size: 1.02rem;}
.passos {display: flex; gap: 8px; margin: 4px 0 22px 0;}
.pas {flex: 1; text-align: center; padding: 8px 4px; border-radius: 10px; font-size: .85rem;
      background: #eef3f4; color: #7a8b95;}
.pas.actiu {background: #1f6f78; color: white; font-weight: 600;}
.pas.fet {background: #d5e9ea; color: #1f6f78;}
.card {border-radius: 16px; padding: 18px 20px; background: #fff; border: 1px solid #e3e9ec;
       box-shadow: 0 2px 10px rgba(16, 42, 52, .05); height: 100%;}
.card.jo {border: 2px solid #1f6f78; box-shadow: 0 4px 18px rgba(31, 111, 120, .18);}
.card .tag {font-size: .75rem; font-weight: 700; text-transform: uppercase; letter-spacing: .04em;}
.card .nom {font-size: 1.05rem; font-weight: 600; margin: 2px 0 10px 0; color: #1d2b36;}
.card .big {font-size: 2rem; font-weight: 750; color: #1d2b36; line-height: 1.1;}
.card .sub {font-size: .85rem; color: #5b6b75; margin: 4px 0 14px 0;}
.card .grid {display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px;}
.card .grid span {display: block; font-size: .75rem; color: #6b7c86; cursor: help;
                  border-bottom: 1px dotted #b9c5cb; width: fit-content;}
.card .grid b {font-size: 1.15rem; color: #1d2b36;}
.positiu {color: #2a9d6f !important;} .negatiu {color: #c8553d !important;}
.nota {font-size: .82rem; color: #6b7c86;}
.rec {background: #f2f6f7; border-left: 4px solid #1f6f78; padding: 10px 14px; border-radius: 8px;
      margin-bottom: 8px;}
</style>
"""


def estil():
    st.markdown(CSS, unsafe_allow_html=True)


@st.cache_resource(show_spinner="Carregant la base de dades de fons…")
def base():
    d = dades.carregar()
    return d, k.rendiments_tots(d)


def passos(actual: int, noms: list[str]):
    html = "".join(
        f'<div class="pas {"actiu" if i == actual else ("fet" if i < actual else "")}">{i + 1}. {n}</div>'
        for i, n in enumerate(noms))
    st.markdown(f'<div class="passos">{html}</div>', unsafe_allow_html=True)


def hero(titol: str, text: str):
    st.markdown(f'<div class="hero"><h2>{titol}</h2><p>{text}</p></div>', unsafe_allow_html=True)


def targeta(etiqueta: str, color: str, nom: str, r: dict, destacada: bool) -> str:
    ind = r["ind"]
    guany = r["final"] - r["aportat"]

    def camp(nom_camp, valor, clau, cls=""):
        return f'<div><span title="{GLOSSARI[clau]}">{nom_camp}</span><b class="{cls}">{valor}</b></div>'

    return f"""
<div class="card {'jo' if destacada else ''}">
  <div class="tag" style="color:{color}">{etiqueta}</div>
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


def glossari():
    with st.expander("📖 Què vol dir cada concepte?"):
        for t, d in GLOSSARI.items():
            st.markdown(f"**{t}.** {d}")
