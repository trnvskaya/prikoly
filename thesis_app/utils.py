import streamlit as st
import pandas as pd
import unicodedata
import time

def load_css():
    st.markdown("""
    <style>
        [data-testid="stAppViewContainer"] { background-color: #ffffff; }
        [data-testid="stHeader"] { background-color: #ffffff; }
        
        /* Nadpisy */
        .main-title {
            font-size: 3.5rem;
            font-weight: 800;
            text-align: center;
            margin-bottom: 0.5rem;
            color: #000000;
            font-family: sans-serif;
        }
        .subtitle {
            font-size: 1.2rem;
            text-align: center;
            color: #666;
            margin-bottom: 3rem;
        }
        
        /* Tlačítka */
        .stButton>button {
            border-radius: 20px;
            font-weight: 600;
            border: 1px solid #e2e8f0;
            background-color: white;
            color: #1e293b;
            padding: 0.5rem 1rem;
        }
        .stButton>button:hover {
            border-color: #3b82f6;
            color: #3b82f6;
            background-color: #f8fafc;
        }
        button[kind="primary"] {
            background-color: #0f172a !important;
            color: #fff !important;
            border: none !important;
        }
        
        /* Karty */
        .result-container, .menu-card, .detail-section {
            background-color: white;
            padding: 1.5rem;
            border-radius: 12px;
            border: 1px solid #e2e8f0;
            margin-bottom: 1rem;
            box-shadow: 0 2px 4px rgba(0,0,0,0.02);
        }
        
        /* --- PATIČKA (MAXIMÁLNÍ VELIKOST) --- */
        .footer-title {
            font-weight: 900 !important;
            font-size: 1.5rem !important; /* Velmi velké */
            margin-bottom: 1rem !important;
            color: #000 !important;
        }
        .footer-text {
            color: #333 !important;
            font-size: 1.2rem !important; /* Velmi velké */
            line-height: 1.6 !important;
        }
        
        [data-testid="stMetricValue"] { color: #1e293b; font-weight: 700; }
    </style>
    """, unsafe_allow_html=True)

def remove_accents(text):
    if pd.isna(text): return ""
    text = str(text)
    nfd = unicodedata.normalize('NFD', text)
    return ''.join(char for char in nfd if unicodedata.category(char) != 'Mn')

# --- ČISTÁ URL NAVIGACE ---
def go_to_page(page_name, exam_type=None, interest_type=None, school_id=None, city=None): 
    params = {"page": page_name}
    if exam_type: params["exam_type"] = exam_type
    if interest_type: params["interest_type"] = interest_type
    if school_id: params["school_id"] = str(school_id)
    if city: params["city"] = city
    
    # Okamžitá změna URL = Okamžitý refresh
    st.query_params.clear()
    st.query_params.update(params)

def go_back():
    qp = st.query_params
    page = qp.get("page", "home")
    exam = qp.get("exam_type", None)
    
    if page == 'city_detail': go_to_page('data_view', exam, 'locations')
    elif page == 'school_detail': go_to_page('data_view', exam, 'schools')
    elif page == 'data_view': go_to_page('interest_selection', exam)
    else: st.query_params.clear()