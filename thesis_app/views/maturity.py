import streamlit as st
from utils import go_back

def maturity_page():
    st.button("← Zpět", on_click=go_back)
    st.title("🎓 Maturitní zkoušky")
    st.warning("Data zatím nejsou k dispozici.")