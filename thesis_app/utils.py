import streamlit as st
import pandas as pd
import unicodedata
import time

# --- CSS STYLY ---
def load_css():
    st.markdown("""
    <style>
        [data-testid="stAppViewContainer"] { background-color: #ffffff; }
        [data-testid="stHeader"] { background-color: #ffffff; }
        [data-testid="stSidebar"] { background-color: #f8fafc; border-right: 1px solid #e2e8f0; }
        
        /* Hlavní nadpis */
        .main-title {
            font-size: 3.5rem;
            font-weight: 800;
            text-align: center;
            margin-bottom: 0.5rem;
            color: #000000;
            font-family: 'Segoe UI', sans-serif;
        }
        .subtitle {
            font-size: 1.2rem;
            text-align: center;
            color: #666;
            margin-bottom: 3rem;
            font-weight: 400;
        }
        
        /* --- KLIKACÍ KARTY (APPLE STYLE) --- */
        /* Odkaz, který obaluje kartu */
        a.card-link {
            text-decoration: none !important;
            color: inherit !important;
            display: block;
            height: 100%;
        }
        a.card-link:hover {
            text-decoration: none !important;
        }

        .custom-card {
            background-color: white;
            border: 1px solid #e5e7eb;
            border-radius: 24px;       /* Větší zaoblení */
            padding: 32px;             /* Více prostoru uvnitř */
            height: 380px;             /* Fixní výška */
            display: flex;
            flex-direction: column;
            justify-content: space-between; /* Nadpis nahoře, zbytek dole */
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.02);
            transition: all 0.3s ease;
            position: relative;
        }
        
        .custom-card:hover {
            box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
            transform: translateY(-4px);
            border-color: #cbd5e1;
            background-color: #fafafa;
        }

        /* Nadpis karty (Školy, Lokality...) */
        .card-header-title {
            font-size: 2.2rem;
            font-weight: 600;
            color: #000;
            line-height: 1.2;
            letter-spacing: -0.02em;
        }

        /* Spodní část (Ikona + Text) */
        .card-footer-content {
            display: flex;
            align-items: center;
            gap: 16px;
        }

        /* Ikona */
        .card-icon-box {
            width: 56px;
            height: 56px;
            border-radius: 16px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.8rem;
            flex-shrink: 0;
        }

        /* Texty */
        .card-text-box {
            display: flex;
            flex-direction: column;
            gap: 4px;
        }

        .card-text-main {
            font-weight: 700;
            font-size: 1.05rem;
            color: #111;
            line-height: 1.3;
        }

        .card-text-sub {
            font-size: 0.9rem;
            color: #64748b;
            line-height: 1.4;
        }

        /* Ostatní tlačítka (Zpět, Filtry...) */
        .stButton>button {
            border-radius: 20px;
            font-weight: 600;
            border: 1px solid #e2e8f0;
            background-color: white;
            color: #1e293b;
            transition: all 0.2s;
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
        
        /* Patička */
        .footer-title {
            font-weight: 900 !important;
            font-size: 1.4rem !important;
            margin-bottom: 0.8rem !important;
            color: #111 !important;
        }
        .footer-text {
            color: #333 !important;
            font-size: 1.1rem !important;
            line-height: 1.6 !important;
        }
        
        .result-container, .detail-section {
            background-color: white;
            padding: 1.5rem;
            border-radius: 12px;
            border: 1px solid #e2e8f0;
            margin-bottom: 1rem;
        }
        
        [data-testid="stMetricValue"] { color: #1e293b; font-weight: 700; }
    </style>
    """, unsafe_allow_html=True)

# --- POMOCNÉ FUNKCE ---
def remove_accents(text):
    if pd.isna(text): return ""
    text = str(text)
    nfd = unicodedata.normalize('NFD', text)
    return ''.join(char for char in nfd if unicodedata.category(char) != 'Mn')

# --- NAVIGACE ---
def go_to_page(page_name, exam_type=None, interest_type=None, school_id=None, city=None): 
    params = {"page": page_name}
    if exam_type: params["exam_type"] = exam_type
    if interest_type: params["interest_type"] = interest_type
    if school_id: params["school_id"] = str(school_id)
    if city: params["city"] = city
    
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