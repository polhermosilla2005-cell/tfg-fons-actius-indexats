"""
Simulador de carteres de fons i ETF (eina del TFG).
Execució:  streamlit run app.py
"""
import streamlit as st

import pag_dades
import pag_recerca
import pag_simulador
import ui

st.set_page_config(page_title="Simulador de carteres · TFG", page_icon="📈", layout="wide")
ui.estil()

pg = st.navigation(
    [st.Page(pag_simulador.pagina, title="Simulador", icon="🧮", url_path="simulador", default=True),
     st.Page(pag_recerca.pagina, title="Actius o indexats? (recerca)", icon="🔬", url_path="recerca"),
     st.Page(pag_dades.pagina, title="Dades i metodologia", icon="🗂️", url_path="dades")],
    position="top")
pg.run()
