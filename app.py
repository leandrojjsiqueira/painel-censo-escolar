import streamlit as st

st.set_page_config(
    page_title="Portal Educacional — Censo Escolar & Rendimento (PR)",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

pg_home = st.Page("pages/home.py", title="Início", icon="🏠", default=True)
pg_micro = st.Page("pages/microdados.py", title="Microdados do Censo Escolar", icon="🏫")
pg_rend = st.Page("pages/rendimento.py", title="Indicadores de Rendimento (a partir de 2007)", icon="📊")

nav = st.navigation([pg_home, pg_micro, pg_rend], position="sidebar")
nav.run()