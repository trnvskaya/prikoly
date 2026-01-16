import streamlit as st
from utils import go_back

def quiz_page():
    st.button("← Zpět", on_click=go_back)
    st.title("🔮 Kalkulačka")
    st.write("Zde bude kalkulačka.")
    # Zde můžete vložit logiku kalkulačky, pokud ji máte hotovou