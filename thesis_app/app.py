import streamlit as st
import os
from utils import load_css, go_to_page, go_back
from views.prihlasky import data_view_page, school_detail_page, city_detail_page
from views.prijimacky import quiz_page
from views.maturity import maturity_page

# --- CONFIG ---
st.set_page_config(page_title="Školství v datech", page_icon="🎓", layout="wide", initial_sidebar_state="collapsed")
load_css()

# --- URL LOGIKA ---
qp = st.query_params
current_page = qp.get('page', 'home')
current_exam = qp.get('exam_type', None)

st.session_state.page = current_page
st.session_state.exam_type = current_exam
st.session_state.interest_type = qp.get('interest_type', None)
st.session_state.selected_school_id = qp.get('school_id', None)
st.session_state.selected_city = qp.get('city', None)

# --- OBRÁZKY ---
def get_image_source(name):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    assets_dir = os.path.join(base_dir, 'assets')
    for ext in ['.svg', '.png', '.jpg', '.jpeg']:
        full_path = os.path.join(assets_dir, name + ext)
        if os.path.exists(full_path): return full_path
    return None

def render_image(name, width=None, use_col=False):
    source = get_image_source(name)
    # Záložní URL
    urls = {
        "hero_image": "https://images.unsplash.com/photo-1524995997946-a1c2e315a42f?q=80&w=2070",
        "feature_graph": "https://img.freepik.com/free-vector/gradient-grainy-gradient-texture_23-2148976749.jpg",
        "feature_ai": "https://img.freepik.com/free-vector/blur-pink-blue-abstract-gradient-background-vector_53876-174836.jpg",
        "logo_msmt": "https://upload.wikimedia.org/wikipedia/commons/e/e4/M%C5%A0MT_logo.svg",
        "logo_cermat": "https://prijimacky.cermat.cz/images/logo-cermat.png",
        "logo_npi": "https://upload.wikimedia.org/wikipedia/commons/e/e3/N%C3%A1rodn%C3%AD_pedagogick%C3%BD_institut_%C4%8Cesk%C3%A9_republiky_logo.svg"
    }
    if not source and name in urls: source = urls[name]
    
    if source:
        if width: st.image(source, width=width)
        else: st.image(source, use_container_width=use_col)

# --- HOME PAGE ---
def home_page():
    st.markdown('<div class="main-title">Školství v datech</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Interaktivní vizualizace výsledků přijímacích a maturitních<br>zkoušek a dat o přihláškách na střední školy</div>', unsafe_allow_html=True)
    
    _, c1, c2, c3, _ = st.columns([3, 1, 1, 1, 3])
    with c1: st.button("Přihlášky", use_container_width=True, on_click=go_to_page, args=('interest_selection', 'prihlasky'))
    with c2: st.button("Přijímačky", use_container_width=True, on_click=go_to_page, args=('interest_selection', 'prijimaci'))
    with c3: st.button("Maturity", use_container_width=True, on_click=go_to_page, args=('interest_selection', 'maturitni'))

    st.write(""); st.write("")
    render_image("hero_image", use_col=True)

    st.markdown("<div style='text-align: center; margin-top: 60px; margin-bottom: 30px; color: #555; font-size: 1.0rem;'>Vycházíme z otevřených dat oficiálních institucí:</div>", unsafe_allow_html=True)
    
    _, c1, c2, c3, _ = st.columns([2, 2, 2, 2, 2], vertical_alignment="center")
    with c1: render_image("logo_msmt", use_col=True)
    with c2: render_image("logo_cermat", use_col=True)
    with c3: render_image("logo_npi", use_col=True)

    st.markdown("---"); st.write("") 
    col_text, col_img = st.columns([1, 1], gap="large", vertical_alignment="center")
    with col_text:
        st.markdown("## Jaká je šance na přijetí?")
        st.write("Sledujte meziroční trendy v počtech přihlášek. Zjistěte, kde je konkurence největší.")
        st.write("")
        st.button("Prozkoumat data", type="primary", key="btn_hero_1", on_click=go_to_page, args=('interest_selection', 'prihlasky'))
    with col_img: render_image("feature_graph", use_col=True)

    st.write(""); st.write("")
    col_img2, col_text2 = st.columns([1, 1], gap="large", vertical_alignment="center")
    with col_img2: render_image("feature_ai", use_col=True)
    with col_text2:
        st.markdown("## Zvládne testy umělá inteligence?")
        st.write("Součástí projektu je unikátní experiment s velkými jazykovými modely (LLM).")
        st.write("")
        st.button("Zobrazit experiment", type="primary", key="btn_hero_2", on_click=go_to_page, args=('quiz',))

    st.markdown("---")
    f1, f2, f3 = st.columns(3)
    with f1: st.markdown('<div class="footer-title">Přehledné grafy</div><div class="footer-text">Data nezobrazujeme staticky. Nástroj umožňuje filtrovat výsledky dynamicky.</div>', unsafe_allow_html=True)
    with f2: st.markdown('<div class="footer-title">Data na jednom místě</div><div class="footer-text">Propojujeme oddělené datové sady o přijímacím řízení a maturitách.</div>', unsafe_allow_html=True)
    with f3: st.markdown('<div class="footer-title">Pro rodiče i uchazeče</div><div class="footer-text">Nástroj je navržen tak, aby pomohl při rozhodování o výběru školy.</div>', unsafe_allow_html=True)
    st.write(""); st.write("")

# --- VÝBĚROVÁ STRÁNKA (PŘIHLÁŠKY/MATURITY) ---
def interest_selection_page():
    st.button("← Zpět", on_click=go_back)
    
    # Texty nadpisů
    type_map = {'prihlasky': 'PŘIHLÁŠEK', 'maturitni': 'MATURIT', 'prijimaci': 'PŘIJÍMAČEK'}
    type_text = type_map.get(st.session_state.exam_type, "DAT")

    st.markdown(f'<div style="text-align: center; text-transform: uppercase; font-weight: 900; font-size: 3rem; color: #000; margin-bottom: 20px; letter-spacing: 1px;">DATA Z {type_text}</div>', unsafe_allow_html=True)
    st.markdown('<div style="text-align: left; font-size: 2.7rem; font-weight: 800; margin-bottom: 80px; color: #000;">Co Vás zajímá?</div>', unsafe_allow_html=True)
    
    c1, c2, c3 = st.columns(3, gap="large")
    current_exam = st.session_state.exam_type
    
    # --- KARTA 1: ŠKOLY (Klikací blok přes <a> tag) ---
    with c1:
        link_schools = f"?page=data_view&exam_type={current_exam}&interest_type=schools"
        st.markdown(f"""
        <a href="{link_schools}" target="_self" class="card-link">
            <div class="custom-card">
                <div class="card-header-title">Školy</div>
                <div class="card-footer-content">
                    <div class="card-icon-box" style="background-color: #fff1e7; color: #ea580c;">🏫</div>
                    <div class="card-text-box">
                        <div class="card-text-main">Kam se hlásíte?</div>
                        <div class="card-text-sub">Zjistěte šance na přijetí a skóre</div>
                    </div>
                </div>
            </div>
        </a>
        """, unsafe_allow_html=True)

    # --- KARTA 2: LOKALITY ---
    with c2:
        link_loc = f"?page=data_view&exam_type={current_exam}&interest_type=locations"
        st.markdown(f"""
        <a href="{link_loc}" target="_self" class="card-link">
            <div class="custom-card">
                <div class="card-header-title">Lokality</div>
                <div class="card-footer-content">
                    <div class="card-icon-box" style="background-color: #eff6ff; color: #3b82f6;">📍</div>
                    <div class="card-text-box">
                        <div class="card-text-main">Kde je největší nával?</div>
                        <div class="card-text-sub">Jak si stojí Praha vs. kraje</div>
                    </div>
                </div>
            </div>
        </a>
        """, unsafe_allow_html=True)

    # --- KARTA 3: PŘEHLED ---
    with c3:
        link_over = f"?page=data_view&exam_type={current_exam}&interest_type=overview"
        st.markdown(f"""
        <a href="{link_over}" target="_self" class="card-link">
            <div class="custom-card">
                <div class="card-header-title">Přehled</div>
                <div class="card-footer-content">
                    <div class="card-icon-box" style="background-color: #f0fdf4; color: #16a34a;">📈</div>
                    <div class="card-text-box">
                        <div class="card-text-main">Jak dopadl letošní rok?</div>
                        <div class="card-text-sub">Velký souhrn a zajímavosti</div>
                    </div>
                </div>
            </div>
        </a>
        """, unsafe_allow_html=True)
    
    # Extra sekce (tlačítka pro úlohy a kalkulačku necháme jako standardní tlačítka)
    if current_exam != 'prihlasky':
        st.markdown("<br><br>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1: st.button("📝 Úlohy a řešení", use_container_width=True, on_click=go_to_page, args=('data_view', current_exam, 'tasks'))
        with c2: st.button("🔮 Kalkulačka bodů", use_container_width=True, on_click=go_to_page, args=('quiz',))

# --- ROUTER ---
def main():
    if current_page == 'home': home_page()
    elif current_page == 'interest_selection': interest_selection_page()
    elif current_page == 'data_view': data_view_page(go_to_page)
    elif current_page == 'school_detail': school_detail_page(go_back)
    elif current_page == 'city_detail': city_detail_page(go_back)
    elif current_page == 'quiz': quiz_page(go_back)
    elif current_page == 'maturity': maturity_page(go_back)
    else: home_page()

if __name__ == "__main__":
    main()