import streamlit as st
from core import ui

st.set_page_config(page_title="IronGrid Energy | Investor portal", page_icon="🔋", layout="wide", initial_sidebar_state="collapsed")
ui.css()
st.logo(str(ui.ASSETS / "logo.svg"), size="large")
page = st.navigation([
    st.Page("views/overview.py", title="Company", default=True),
    st.Page("views/financials.py", title="Financial model", url_path="financials"),
    st.Page("views/investors.py", title="Investors", url_path="investors"),
    st.Page("views/scenario.py", title="Scenarios", url_path="scenarios"),
    st.Page("views/tools.py", title="Tools and audit", url_path="tools"),
], position="top")
page.run()
ui.footer()
