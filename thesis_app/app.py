import streamlit as st
import os
from utils import load_css, go_to_page, go_back
from views.prihlasky import data_view_page, school_detail_page, city_detail_page
from views.prijimacky import quiz_page
from views.maturity import maturity_page

# --- CONFIG ---
st.set_page_config(page_title="Školství v datech", page_icon="🎓", layout="wide", initial_sidebar_state="collapsed")
load_css()

# --- HLAVNÍ MOZEK APLIKACE (URL) ---
# Čteme POUZE z URL. Ignorujeme session_state pro navigaci.
qp = st.query_params
current_page = qp.get('page', 'home')
current_exam = qp.get('exam_type', None)

# Uložíme do session_state jen pro komponenty, které to potřebují (filtry)
st.session_state.page = current_page
st.session_state.exam_type = current_exam
st.session_state.interest_type = qp.get('interest_type', None)
st.session_state.selected_school_id = qp.get('school_id', None)
st.session_state.selected_city = qp.get('city', None)


# --- OBRÁZKY (HD KVALITA) ---
def get_img_path(filename):
    """Najde soubor v assets. Podporuje SVG, PNG, JPG."""
    base = os.path.dirname(os.path.abspath(__file__))
    assets = os.path.join(base, 'assets')
    
    # 1. Zkusíme přesný název
    if os.path.exists(os.path.join(assets, filename)):
        return os.path.join(assets, filename)
        
    # 2. Zkusíme s příponami (pro případ, že zadáte jen jméno)
    for ext in ['.svg', '.png', '.jpg', '.jpeg']:
        full = os.path.join(assets, filename + ext)
        if os.path.exists(full): return full
    return None

def render_image(name, width=None, use_col=False):
    path = get_img_path(name)
    if path:
        if width: st.image(path, width=width)
        else: st.image(path, use_container_width=use_col)
    else:
        # Záložní online řešení, kdyby se stahování nepovedlo
        urls = {
            "hero_image": "https://images.unsplash.com/photo-1524995997946-a1c2e315a42f?q=80&w=2070",
            "feature_graph": "https://img.freepik.com/free-vector/gradient-grainy-gradient-texture_23-2148976749.jpg",
            "logo_msmt": "https://upload.wikimedia.org/wikipedia/commons/e/e4/M%C5%A0MT_logo.svg"
        }
        if name in urls:
            if width: st.image(urls[name], width=width)
            else: st.image(urls[name], use_container_width=use_col)
        else:
            st.warning(f"Chybí: {name}")

# --- HOME PAGE ---
def home_page():
    st.markdown('<div class="main-title">Školství v datech</div>', unsafe_allow_html=True)
    st.markdown('<div class="subtitle">Interaktivní vizualizace výsledků přijímacích a maturitních<br>zkoušek a dat o přihláškách na střední školy</div>', unsafe_allow_html=True)
    
    _, c1, c2, c3, _ = st.columns([3, 1, 1, 1, 3])
    with c1: st.button("Přihlášky", use_container_width=True, on_click=go_to_page, args=('interest_selection', 'prihlasky'))
    with c2: st.button("Přijímačky", use_container_width=True, on_click=go_to_page, args=('interest_selection', 'prijimaci'))
    with c3: st.button("Maturity", use_container_width=True, on_click=go_to_page, args=('interest_selection', 'maturitni'))

    st.write(""); st.write("")

    # Hero image
    render_image("hero_image", use_col=True)

    # Loga (HD kvalita)
    st.markdown("<div style='text-align: center; margin-top: 60px; margin-bottom: 30px; color: #555; font-size: 1.5rem;'>Vycházíme z otevřených dat oficiálních institucí:</div>", unsafe_allow_html=True)
    

    _, c1, c2, c3, _ = st.columns([2, 2, 2, 2, 2], vertical_alignment="center")
    with c1: render_image("logo_msmt", use_col=True)
    with c2: render_image("logo_cermat", use_col=True)
    with c3: render_image("logo_npi", use_col=True)

    st.markdown("---"); st.write("") 

    col_text, col_img = st.columns([1, 1], gap="large", vertical_alignment="center")
    with col_text:
        st.markdown("## Jaká je šance na přijetí?")
        st.write("Sledujte meziroční trendy v počtech přihlášek a kapacitách škol. Náš nástroj vám ukáže, jak se mění přetlak na gymnáziích a středních odborných školách mezi lety 2024 a 2025. Zjistěte, kde je konkurence největší.")
        st.write("")
        st.button("Prozkoumat data", type="primary", key="btn_hero_1", on_click=go_to_page, args=('interest_selection', 'prihlasky'))
    with col_img:
        render_image("feature_graph", use_col=True)

    st.write(""); st.write("")

    col_img2, col_text2 = st.columns([1, 1], gap="large", vertical_alignment="center")
    with col_img2:
        render_image("feature_ai", use_col=True)
    with col_text2:
        st.markdown("## Zvládne testy umělá inteligence?")
        st.write("Součástí projektu je unikátní experiment s velkými jazykovými modely (LLM). Podívejte se na analýzu, jak si moderní AI poradila s ostrými testy od Cermatu v porovnání s reálnými studenty.")
        st.write("")
        st.button("Zobrazit experiment", type="primary", key="btn_hero_2", on_click=go_to_page, args=('quiz',))

    st.markdown("---")

    # Patička (VELKÁ)
    f1, f2, f3 = st.columns(3)
    with f1:
        st.markdown('<div class="footer-title">Přehledné grafy</div>', unsafe_allow_html=True)
        st.markdown('<div class="footer-text">Data nezobrazujeme staticky. Nástroj umožňuje filtrovat výsledky podle škol, krajů i let a dynamicky vykresluje grafy pro okamžitý přehled o vybraných parametrech.</div>', unsafe_allow_html=True)
    with f2:
        st.markdown('<div class="footer-title">Data na jednom místě</div>', unsafe_allow_html=True)
        st.markdown('<div class="footer-text">Propojujeme oddělené datové sady o přijímacím řízení a maturitách. Díky tomu lze na jednom místě sledovat vztah mezi poptávkou po škole a následnými studijními výsledky.</div>', unsafe_allow_html=True)
    with f3:
        st.markdown('<div class="footer-title">Pro rodiče i uchazeče</div>', unsafe_allow_html=True)
        st.markdown('<div class="footer-text">Nástroj je navržen tak, aby pomohl při rozhodování o výběru školy a poskytl reálný obraz o náročnosti studia.</div>', unsafe_allow_html=True)
    
    st.write(""); st.write("")

# --- OSTATNÍ STRÁNKY ---
def interest_selection_page():
    st.button("← Zpět", on_click=go_back)
    
    title_map = {'maturitni': '🎓 Maturitní zkoušky', 'prijimaci': '📚 Přijímací zkoušky', 'prihlasky': '📋 Data z přihlášek'}
    curr_title = title_map.get(st.session_state.exam_type, "Data")
    
    # 1. Hlavní nadpis stránky
    st.title(curr_title)
    
    # 2. Podnadpis "Co vás zajímá?" - OPRAVENO (HTML místo ##)
    st.markdown("""
        <div style="text-align: center; margin-top: 20px; margin-bottom: 40px;">
            <h2 style="font-size: 2rem; font-weight: 600; color: #1e293b; margin: 0;">Co vás zajímá?</h2>
        </div>
    """, unsafe_allow_html=True)
    
    c1, c2, c3 = st.columns(3)
    
    # DŮLEŽITÉ: Předáváme st.session_state.exam_type, aby se neztratil
    current_exam = st.session_state.exam_type
    
    with c1:
        st.markdown("""<div class="menu-card"><h2>🏫</h2><h3>Školy</h3><p style="color: #666;">Žebříčky a detaily.</p></div>""", unsafe_allow_html=True)
        st.button("Prohlédnout školy", use_container_width=True, on_click=go_to_page, args=('data_view', current_exam, 'schools'))
    with c2:
        st.markdown("""<div class="menu-card"><h2>📍</h2><h3>Lokality</h3><p style="color: #666;">Města a kraje.</p></div>""", unsafe_allow_html=True)
        st.button("Prohlédnout lokality", use_container_width=True, on_click=go_to_page, args=('data_view', current_exam, 'locations'))
    with c3:
        st.markdown("""<div class="menu-card"><h2>📈</h2><h3>Přehled</h3><p style="color: #666;">Trendy a souhrny.</p></div>""", unsafe_allow_html=True)
        st.button("Celkový přehled", use_container_width=True, on_click=go_to_page, args=('data_view', current_exam, 'overview'))
    
    if current_exam != 'prihlasky':
        st.markdown("<br>", unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1: st.button("📝 Úlohy a řešení", use_container_width=True, on_click=go_to_page, args=('data_view', current_exam, 'tasks'))
        with c2: st.button("🔮 Kalkulačka bodů", use_container_width=True, on_click=go_to_page, args=('quiz',))

# --- ROUTER ---
def main():
    # Rozhodujeme se POUZE podle URL (current_page)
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