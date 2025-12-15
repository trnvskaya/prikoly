import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import unicodedata

# --- HELPER FUNCTIONS ---
def remove_accents(text):
    """Odstraní diakritiku z textu pro fuzzy vyhledávání"""
    if pd.isna(text):
        return ""
    text = str(text)
    nfd = unicodedata.normalize('NFD', text)
    return ''.join(char for char in nfd if unicodedata.category(char) != 'Mn')

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Statistiky zkoušek ČR",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS ---
# --- CUSTOM CSS ---
st.markdown("""
<style>
    [data-testid="stAppViewContainer"] { background-color: #f8fafc; }
    [data-testid="stHeader"] { background-color: #ffffff; }
    [data-testid="stSidebar"] { background-color: #ffffff; border-right: 1px solid #e2e8f0; }
    
    .stButton>button {
        width: 100%;
        background-color: #ffffff;
        color: #1e293b;
        border: 1px solid #cbd5e1;
        padding: 1.5rem;
        border-radius: 0.75rem;
        font-weight: 600;
        box-shadow: 0 1px 2px rgba(0,0,0,0.05);
        transition: all 0.2s;
    }
    .stButton>button:hover {
        border-color: #3b82f6;
        color: #3b82f6;
        background-color: #eff6ff;
        transform: translateY(-2px);
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
    }
    
    .menu-card {
        text-align: center;
        padding: 20px;
        background: white;
        border-radius: 15px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        border: 1px solid #f1f5f9;
        height: 100%;
    }
    
    [data-testid="stMetricValue"] { color: #1e293b; font-weight: 700; }
    h1, h2, h3 { color: #0f172a; }
    
    .result-container {
        background-color: white;
        padding: 1.5rem;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
        margin-bottom: 1rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.02);
        /* ODSTRANĚNO: cursor: pointer; */
        /* ODSTRANĚNO: transition: all 0.2s; */
    }
    /* ODSTRANĚNO celé:
    .result-container:hover {
        border-color: #3b82f6;
        box-shadow: 0 4px 8px rgba(59,130,246,0.1);
        transform: translateY(-2px);
    }
    */
    
    .stProgress > div > div > div > div {
        background-color: #3b82f6;
    }
    
    .detail-section {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# --- STATE MANAGEMENT ---
if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'exam_type' not in st.session_state:
    st.session_state.exam_type = None
if 'interest_type' not in st.session_state:
    st.session_state.interest_type = None
if 'selected_school_id' not in st.session_state:
    st.session_state.selected_school_id = None
if 'selected_city' not in st.session_state:  
    st.session_state.selected_city = None

# --- NAVIGATION FUNCTIONS ---
def go_to_page(page_name, exam_type=None, interest_type=None, school_id=None, city=None): 
    st.session_state.page = page_name
    if exam_type:
        st.session_state.exam_type = exam_type
    if interest_type:
        st.session_state.interest_type = interest_type
    if school_id is not None:
        st.session_state.selected_school_id = school_id
    if city is not None:  # NOVÉ
        st.session_state.selected_city = city

def go_back():
    if st.session_state.page == 'city_detail':  
        st.session_state.page = 'data_view'
        st.session_state.selected_city = None
    elif st.session_state.page == 'school_detail':
        st.session_state.page = 'data_view'
        st.session_state.selected_school_id = None
    elif st.session_state.page == 'data_view':
        st.session_state.page = 'interest_selection'
    elif st.session_state.page == 'interest_selection':
        st.session_state.page = 'home'
        st.session_state.exam_type = None
    elif st.session_state.page == 'quiz':
        st.session_state.page = 'interest_selection'

# --- DATA LOADING & PROCESSING (CACHED) ---

@st.cache_data
def load_prihlasky_data():
    """Načte surová data z Parquetu."""
    try:
        df = pd.read_parquet('NEW DATA PARQUET/Prihlasky_24_25_komplet_FINAL.parquet')
        return df
    except FileNotFoundError:
        return None

@st.cache_data
def process_filtered_data(df, selected_years):
    """Zpracuje data po vyfiltrování roků."""
    if df is None:
        return None, None, None

    if selected_years:
        df = df[df['rok'].isin(selected_years)].copy()
    else:
        return None, None, None

    # Převod datových typů
    num_cols = ['c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor']
    for col in num_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.replace(',', '.', regex=False)
            df[col] = df[col].replace({'None': None, 'nan': None, '': None})
            df[col] = pd.to_numeric(df[col], errors='coerce')

    for i in range(1, 6):
        col = f'ss{i}_prijat'
        if col in df.columns:
            df[col] = df[col].astype(str).replace({'True': '1', 'False': '0', '1': '1', '2': '0', 'None': '0', 'nan': '0'})
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)

    # Agregace škol
    schools_list = []
    for i in range(1, 6):
        redizo_col = f'ss{i}_redizo'
        nazev_col = f'ss{i}_nazev_skoly'
        kraj_col = f'ss{i}_kraj'
        misto_col = f'ss{i}_misto'
        prijat_col = f'ss{i}_prijat'
        
        if nazev_col not in df.columns: 
            continue
        
        if redizo_col not in df.columns:
            df[redizo_col] = None

        valid = df[df[nazev_col].notna()].copy()
        
        if not valid.empty:
            valid[redizo_col] = valid[redizo_col].fillna(valid[nazev_col])
            valid[redizo_col] = valid[redizo_col].astype(str)
            valid[nazev_col] = valid[nazev_col].astype(str).str.strip()

            stats = valid.groupby(redizo_col).agg({
                'c_m_procentni_skor': 'mean',
                prijat_col: 'sum',
                nazev_col: 'first',
                kraj_col: 'first',
                misto_col: 'first'
            }).reset_index()
            
            counts = valid.groupby(redizo_col).size().reset_index(name='prihlasek')
            stats = stats.merge(counts, on=redizo_col)
            
            stats.columns = ['redizo', 'skore', 'prijato', 'nazev', 'kraj', 'misto', 'prihlasek']
            schools_list.append(stats)
            
    if schools_list:
        all_schools = pd.concat(schools_list, ignore_index=True)
        
        final_schools = all_schools.groupby('redizo').agg({
            'skore': 'mean',
            'prijato': 'sum',
            'prihlasek': 'sum',
            'nazev': lambda x: x.mode()[0] if len(x.mode()) > 0 else x.iloc[0],
            'kraj': 'first',
            'misto': 'first'
        }).reset_index()
        
        final_schools['uspesnost'] = (final_schools['prijato'] / final_schools['prihlasek'] * 100).round(1)
        final_schools['skore'] = final_schools['skore'].fillna(0)
        final_schools['nazev'] = final_schools['nazev'].astype(str).str.strip()
        final_schools = final_schools.sort_values('skore', ascending=False).reset_index(drop=True)
    else:
        final_schools = None

    # Agregace měst
    cities_list = []
    for i in range(1, 6):
        misto = f'ss{i}_misto'
        redizo = f'ss{i}_redizo'
        prijat_col = f'ss{i}_prijat'
        kraj_col = f'ss{i}_kraj'
        
        if misto not in df.columns: 
            continue

        valid = df[df[misto].notna()].copy()
        if not valid.empty:
            stats = valid.groupby(misto).agg({
                'c_m_procentni_skor': 'mean',
                prijat_col: 'sum',
                redizo: 'nunique', 
                kraj_col: 'first'
            }).reset_index()
            counts = valid.groupby(misto).size().reset_index(name='prihlasek')
            stats = stats.merge(counts, on=misto)
            stats.columns = ['misto', 'skore', 'prijato', 'pocet_skol', 'kraj', 'prihlasek']
            cities_list.append(stats)

    if cities_list:
        all_cities = pd.concat(cities_list, ignore_index=True)
        final_cities = all_cities.groupby('misto').agg({
            'skore': 'mean',
            'prijato': 'sum',
            'prihlasek': 'sum',
            'pocet_skol': 'max',
            'kraj': 'first'
        }).reset_index()
        final_cities['uspesnost'] = (final_cities['prijato'] / final_cities['prihlasek'] * 100).round(1)
        final_cities['skore'] = final_cities['skore'].fillna(0)
        final_cities = final_cities.sort_values('skore', ascending=False).reset_index(drop=True)
    else:
        final_cities = None

    # Přehled
    overview = df.groupby('rok').agg({
        'c_m_procentni_skor': 'mean',
        'c_procentni_skor': 'mean',
        'm_procentni_skor': 'mean',
    }).reset_index()
    overview['celkem'] = df.groupby('rok').size().values
    
    return final_schools, final_cities, overview

@st.cache_data
def get_school_detail_data(df, school_id, selected_years):
    """Načte detailní data pro konkrétní školu."""
    if df is None or school_id is None:
        return None
    
    # Filter by years
    if selected_years:
        df = df[df['rok'].isin(selected_years)].copy()
    
    # Převod datových typů - DŮLEŽITÉ: MUSÍ BÝT PŘED AGREGACÍ
    num_cols = ['c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor']
    for col in num_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.replace(',', '.', regex=False)
            df[col] = df[col].replace({'None': None, 'nan': None, '': None})
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # NOVÉ: Převod prijat na čísla PRO VŠECHNY ss1-ss5
    for i in range(1, 6):
        prijat_col = f'ss{i}_prijat'
        if prijat_col in df.columns:
            df[prijat_col] = df[prijat_col].astype(str).replace({
                'True': '1', 'False': '0', '1': '1', '2': '0', 
                'None': '0', 'nan': '0', '': '0'
            })
            df[prijat_col] = pd.to_numeric(df[prijat_col], errors='coerce').fillna(0).astype(int)
    
    # Collect all rows where this school appears
    school_data = []
    for i in range(1, 6):
        redizo_col = f'ss{i}_redizo'
        if redizo_col not in df.columns:
            continue
            
        mask = df[redizo_col].astype(str) == str(school_id)
        subset = df[mask].copy()
        
        if not subset.empty:
            subset['priorita'] = i
            # Add relevant columns
            cols_to_keep = ['rok', 'kolo', 'c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor', 'priorita']
            
            # Add school-specific columns
            school_cols = [
                f'ss{i}_nazev_skoly', f'ss{i}_kraj', f'ss{i}_misto', 
                f'ss{i}_nazev_oboru', f'ss{i}_kkov', f'ss{i}_forma',
                f'ss{i}_delka', f'ss{i}_jazyk', f'ss{i}_cizi_jazyk',
                f'ss{i}_kapacita_skoly', f'ss{i}_kapacita_oboru',
                f'ss{i}_prijat', f'ss{i}_zrizovatel_txt'
            ]
            
            for col in school_cols:
                if col in subset.columns:
                    new_col_name = col.replace(f'ss{i}_', '')
                    subset[new_col_name] = subset[col]
                    cols_to_keep.append(new_col_name)
            
            school_data.append(subset[cols_to_keep])
    
    if school_data:
        result = pd.concat(school_data, ignore_index=True)
        
        # ZAJISTI ŽE prijat JE NUMERIC
        if 'prijat' in result.columns:
            result['prijat'] = pd.to_numeric(result['prijat'], errors='coerce').fillna(0).astype(int)
        
        return result
    return None

@st.cache_data
def get_city_detail_data(df, city_name, selected_years):
    """Načte detailní data pro konkrétní město."""
    if df is None or city_name is None:
        return None
    
    # Filter by years
    if selected_years:
        df = df[df['rok'].isin(selected_years)].copy()
    
    # Převod datových typů
    num_cols = ['c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor']
    for col in num_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.replace(',', '.', regex=False)
            df[col] = df[col].replace({'None': None, 'nan': None, '': None})
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Převod prijat
    for i in range(1, 6):
        prijat_col = f'ss{i}_prijat'
        if prijat_col in df.columns:
            df[prijat_col] = df[prijat_col].astype(str).replace({
                'True': '1', 'False': '0', '1': '1', '2': '0', 
                'None': '0', 'nan': '0', '': '0'
            })
            df[prijat_col] = pd.to_numeric(df[prijat_col], errors='coerce').fillna(0).astype(int)
    
    # Collect all schools in this city
    city_schools = []
    
    for i in range(1, 6):
        misto_col = f'ss{i}_misto'
        redizo_col = f'ss{i}_redizo'
        nazev_col = f'ss{i}_nazev_skoly'
        prijat_col = f'ss{i}_prijat'
        
        if misto_col not in df.columns:
            continue
        
        # Filter by city
        city_df = df[df[misto_col] == city_name].copy()
        
        if not city_df.empty:
            # Aggregate by school
            school_stats = city_df.groupby(redizo_col).agg({
                'c_m_procentni_skor': 'mean',
                prijat_col: 'sum',
                nazev_col: 'first'
            }).reset_index()
            
            counts = city_df.groupby(redizo_col).size().reset_index(name='prihlasek')
            school_stats = school_stats.merge(counts, on=redizo_col)
            
            school_stats.columns = ['redizo', 'skore', 'prijato', 'nazev', 'prihlasek']
            city_schools.append(school_stats)
    
    if city_schools:
        all_schools = pd.concat(city_schools, ignore_index=True)
        
        # Final aggregation
        final_schools = all_schools.groupby('redizo').agg({
            'skore': 'mean',
            'prijato': 'sum',
            'prihlasek': 'sum',
            'nazev': lambda x: x.mode()[0] if len(x.mode()) > 0 else x.iloc[0]
        }).reset_index()
        
        final_schools['uspesnost'] = (final_schools['prijato'] / final_schools['prihlasek'] * 100).round(1)
        final_schools = final_schools.sort_values('skore', ascending=False).reset_index(drop=True)
        
        return final_schools
    
    return None

# --- MOCK DATA ---
def get_mock_data():
    df_schools = pd.DataFrame({
        'redizo': range(1, 11),
        'nazev': [f'Gymnázium {i}' for i in range(1, 11)],
        'misto': ['Praha', 'Brno', 'Ostrava', 'Plzeň', 'Liberec'] * 2,
        'kraj': ['Praha', 'JMK', 'MSK', 'PLK', 'LBK'] * 2,
        'skore': [85, 82, 79, 78, 76, 75, 74, 72, 70, 68],
        'uspesnost': [25, 30, 45, 50, 60, 65, 70, 75, 80, 85],
        'prijato': [25, 30, 45, 50, 60, 65, 70, 75, 80, 85],
        'prihlasek': [100]*10
    })
    return df_schools, df_schools, None

# --- PAGES ---

def home_page():
    st.markdown("<div style='text-align: center; padding: 50px 0;'>", unsafe_allow_html=True)
    st.title("📊 Statistiky zkoušek ČR")
    st.markdown("</div>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("### Vyberte typ dat k analýze")
        st.write("")
        # OPRAVA: Přidej on_click callback
        st.button("🎓 Maturitní zkoušky", key="mat", on_click=go_to_page, args=('interest_selection', 'maturitni'))
        st.write("")
        st.button("📚 Přijímací zkoušky", key="prij", on_click=go_to_page, args=('interest_selection', 'prijimaci'))
        st.write("")
        st.button("📋 Data z přihlášek (2024/25)", key="prihl", on_click=go_to_page, args=('interest_selection', 'prihlasky'))

def interest_selection_page():
    col_back, col_title = st.columns([1, 5])
    with col_back:
        st.button("← Zpět", on_click=go_back)
    with col_title:
        title_map = {'maturitni': '🎓 Maturitní zkoušky', 'prijimaci': '📚 Přijímací zkoušky', 'prihlasky': '📋 Data z přihlášek'}
        st.title(title_map.get(st.session_state.exam_type, "Data"))

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("### Co vás zajímá?")
    st.markdown("<br>", unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div class="menu-card">
            <h2>🏫</h2>
            <h3>Školy</h3>
            <p style="color: #64748b;">Žebříčky škol, úspěšnost přijetí a průměrná skóre.</p>
        </div>
        """, unsafe_allow_html=True)
        # OPRAVA: Přidej on_click callback
        st.button("Prohlédnout školy", use_container_width=True, on_click=go_to_page, args=('data_view',), kwargs={'interest_type': 'schools'})

    with col2:
        st.markdown("""
        <div class="menu-card">
            <h2>📍</h2>
            <h3>Lokality</h3>
            <p style="color: #64748b;">Analýza výsledků podle měst a krajů.</p>
        </div>
        """, unsafe_allow_html=True)
        # OPRAVA: Přidej on_click callback
        st.button("Prohlédnout lokality", use_container_width=True, on_click=go_to_page, args=('data_view',), kwargs={'interest_type': 'locations'})

    with col3:
        st.markdown("""
        <div class="menu-card">
            <h2>📈</h2>
            <h3>Přehled</h3>
            <p style="color: #64748b;">Celkové statistiky, vývoj v čase a trendy.</p>
        </div>
        """, unsafe_allow_html=True)
        # OPRAVA: Přidej on_click callback
        st.button("Celkový přehled", use_container_width=True, on_click=go_to_page, args=('data_view',), kwargs={'interest_type': 'overview'})
    
    st.markdown("<br>", unsafe_allow_html=True)
    if st.session_state.exam_type != 'prihlasky':
        c1, c2 = st.columns(2)
        with c1:
             # OPRAVA: Přidej on_click callback
             st.button("📝 Úlohy a řešení", use_container_width=True, on_click=go_to_page, args=('data_view',), kwargs={'interest_type': 'tasks'})
        with c2:
             # OPRAVA: Přidej on_click callback
             st.button("🔮 Kalkulačka bodů", use_container_width=True, on_click=go_to_page, args=('quiz',), kwargs={'interest_type': 'calculator'})

def data_view_page():
    # Sidebar Filters
    with st.sidebar:
        st.header("⚙️ Filtry")
        st.markdown("---")
        
        available_years = [2025, 2024]
        selected_years = st.multiselect(
            "📅 Vyberte rok(y):",
            available_years,
            default=[2025, 2024]
        )
        
        st.info("💡 Výběr roku automaticky přepočítá všechny statistiky.")
        
        st.markdown("---")
        if st.button("🧹 Vymazat cache a načíst znovu"):
            st.cache_data.clear()
            st.rerun()

    # Top Navigation
    col_back, col_title = st.columns([1, 5])
    with col_back:
        st.button("← Zpět", on_click=go_back)

    # Load Data
    if st.session_state.exam_type == 'prihlasky':
        raw_df = load_prihlasky_data()
        
        if raw_df is not None:
            schools_df, cities_df, overview_df = process_filtered_data(raw_df, selected_years)
        else:
            st.warning("Data nebyla nalezena, používám demo data.")
            schools_df, cities_df, overview_df = get_mock_data()
    else:
         schools_df, cities_df, overview_df = get_mock_data()

        # Najdi tuto sekci v data_view_page() a nahraď ji:

        # --- VIEW: SCHOOLS ---
    if st.session_state.interest_type == 'schools':
        with col_title: 
            st.title("🏫 Statistiky škol")
        
        if schools_df is not None:
            schools_df['nazev_normalized'] = schools_df['nazev'].apply(remove_accents).str.lower().str.strip()
            
            # VYHLEDÁVÁNÍ
            st.markdown("### 🔍 Vyhledávání školy")
            
            st.markdown("""
            <style>
            div[data-testid="column"]:nth-of-type(2) button {
                margin-top: 0px;
                position: relative;
                top: 2px;
                height: 46px;
                padding-top: 0px;
                padding-bottom: 0px;
            }
            </style>
            """, unsafe_allow_html=True)
            
            col_search, col_button = st.columns([6, 1], vertical_alignment="bottom")
            
            with col_search:
                search_input = st.text_input(
                    "Hledat školu",
                    placeholder="např. Smíchovská, gymnazium...",
                    key="main_search_input",
                    label_visibility="collapsed"
                )
            
            with col_button:
                fuzzy_search_clicked = st.button("🔎", use_container_width=True, type="primary", help="Klikněte pro hledání")
            
            # LOGIKA VYHLEDÁVÁNÍ
            if (fuzzy_search_clicked or search_input) and search_input:
                search_normalized = remove_accents(search_input).lower().strip()
                
                display_df = schools_df[
                    schools_df['nazev_normalized'].str.contains(search_normalized, na=False, regex=False)
                ].copy()
                
                if len(display_df) > 0:
                    st.success(f"✅ Nalezeno {len(display_df)} škol odpovídajících '{search_input}'")
                    display_df = display_df.sort_values('skore', ascending=False)
                else:
                    st.warning(f"❌ Žádná shoda pro '{search_input}'")
                    display_df = pd.DataFrame()
            else:
                display_df = schools_df.head(10)
                st.subheader("🏆 TOP 10 škol dle průměrného skóre")
                st.caption("💡 Pro vyhledání konkrétní školy zadejte název výše")
            
            # VÝPIS KARET
            if not display_df.empty:
                for idx, row in display_df.iterrows():
                    st.markdown(f"""
                    <div class="result-container">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                            <h3 style="margin:0;">{row['nazev']}</h3>
                            <span style="background-color:#eff6ff; color:#1d4ed8; padding:4px 12px; border-radius:15px; font-weight:bold;">
                                {row['skore']:.1f} % skóru
                            </span>
                        </div>
                        <div style="display: flex; gap: 20px; color: #64748b; font-size: 0.9rem; margin-bottom: 15px;">
                            <span>📍 {row['misto']}</span>
                            <span>🗺️ {row['kraj']}</span>
                            <span>🆔 IZO: {row['redizo']}</span>
                        </div>
                        <div style="display: flex; justify-content: space-between; text-align: center; margin-bottom: 15px;">
                            <div>
                                <div style="font-weight:bold; font-size:1.1rem;">{int(row['prihlasek'])}</div>
                                <div style="font-size:0.8rem; color:#64748b;">Přihlášek</div>
                            </div>
                            <div>
                                <div style="font-weight:bold; font-size:1.1rem;">{int(row['prijato'])}</div>
                                <div style="font-size:0.8rem; color:#64748b;">Přijato</div>
                            </div>
                            <div>
                                <div style="font-weight:bold; font-size:1.1rem; color: {'#10b981' if row['uspesnost'] > 50 else '#f59e0b'};">
                                    {row['uspesnost']:.1f}%
                                </div>
                                <div style="font-size:0.8rem; color:#64748b;">Úspěšnost</div>
                            </div>
                        </div>
                    """, unsafe_allow_html=True)
                    
                    st.button(
                        "📊 Zobrazit detailní profil",
                        key=f"detail_{row['redizo']}",
                        use_container_width=True,
                        on_click=go_to_page,
                        args=('school_detail',),
                        kwargs={'school_id': row['redizo']}
                    )
                    
                    st.markdown("</div><br>", unsafe_allow_html=True)
        else:
            st.info("Pro vybrané roky nejsou k dispozici žádná data.")

    # --- VIEW: LOCATIONS ---
    elif st.session_state.interest_type == 'locations':
        with col_title: 
            st.title("📍 Statistiky lokalit")

        if cities_df is not None:
            cities_df['misto_normalized'] = cities_df['misto'].apply(remove_accents).str.lower().str.strip()
            
            search_city_text = st.text_input(
                "🔍 Vyhledat město:",
                placeholder="Např: Praha, Brno, Ceske Budejovice..."
            )

            if search_city_text:
                search_normalized = remove_accents(search_city_text).lower().strip()
                display_df = cities_df[
                    cities_df['misto_normalized'].str.contains(search_normalized, na=False, regex=False)
                ].copy()
                
                if len(display_df) > 0:
                    st.caption(f"✅ Nalezeno {len(display_df)} lokalit.")
                    display_df = display_df.sort_values('skore', ascending=False)
                else:
                    st.warning(f"❌ Nenalezeno město odpovídající hledání '{search_city_text}'")
                    display_df = pd.DataFrame()
            else:
                display_df = cities_df.head(10)
                st.subheader("🏆 TOP 10 měst dle výsledků")

            if len(display_df) > 0:
                fig = px.bar(
                    display_df.head(15), x='misto', y='skore',
                    color='skore', color_continuous_scale='Blues',
                    title="Porovnání průměrného skóre",
                    labels={'misto': 'Město', 'skore': 'Skóre'}
                )
                fig.update_layout(height=300, margin=dict(l=0, r=0, t=30, b=0))
                st.plotly_chart(fig, use_container_width=True)

                for _, row in display_df.iterrows():
                    # Karta města
                    st.markdown(f"""
                    <div class="result-container">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div>
                                <h3 style="margin:0;">{row['misto']}</h3>
                                <p style="margin:0; color:#64748b; font-size:0.9rem;">{row['kraj']}</p>
                            </div>
                            <div style="text-align:right;">
                                <h2 style="margin:0; color:#3b82f6;">{row['skore']:.1f}</h2>
                                <p style="margin:0; color:#64748b; font-size:0.8rem;">Prům. skóre</p>
                            </div>
                        </div>
                        <hr style="margin: 10px 0; border: 0; border-top: 1px solid #f1f5f9;">
                        <div style="display: flex; gap: 30px; margin-bottom: 15px;">
                            <span>🏫 <b>{int(row['pocet_skol'])}</b> škol</span>
                            <span>📄 <b>{int(row['prihlasek'])}</b> přihlášek</span>
                            <span>✅ <b>{row['uspesnost']:.1f}%</b> úspěšnost</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Tlačítko pro detail
                    st.button(
                        "📊 Zobrazit detailní profil města",
                        key=f"city_{row['misto']}",
                        use_container_width=True,
                        on_click=go_to_page,
                        args=('city_detail',),
                        kwargs={'city': row['misto']}
                    )
                    
                    st.markdown("</div><br>", unsafe_allow_html=True)
        else:
            st.info("Žádná data pro lokality.")

    # --- VIEW: OVERVIEW ---
    elif st.session_state.interest_type == 'overview':
        with col_title: 
            st.title("📈 Celkový přehled")
        
        if overview_df is not None and schools_df is not None:
            if not overview_df.empty:
                # ZÁKLADNÍ METRIKY
                avg_score = overview_df['c_m_procentni_skor'].mean()
                total_students = overview_df['celkem'].sum()
                
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Průměrné skóre (ČJ+M)", f"{avg_score:.1f} b")
                c2.metric("Celkem uchazečů", f"{total_students:,}")
                c3.metric("Analyzované roky", ", ".join(map(str, sorted(selected_years))))
                c4.metric("Počet škol celkem", len(schools_df))
                
                st.markdown("---")
                
                # VÝVOJ V ČASE
                st.markdown('<div class="detail-section">', unsafe_allow_html=True)
                st.subheader("📊 Vývoj výsledků v čase")
                
                col_graph1, col_graph2 = st.columns(2)
                
                with col_graph1:
                    # Graf - vývoj skóre
                    fig1 = go.Figure()
                    fig1.add_trace(go.Bar(
                        x=overview_df['rok'], 
                        y=overview_df['c_m_procentni_skor'],
                        name='ČJ + Matematika',
                        marker_color='#3b82f6'
                    ))
                    fig1.update_layout(
                        title="Průměrné skóre ČJ+M",
                        xaxis_title="Rok",
                        yaxis_title="Skóre",
                        template="plotly_white",
                        height=350
                    )
                    st.plotly_chart(fig1, use_container_width=True)
                
                with col_graph2:
                    # Graf - počet uchazečů
                    fig2 = go.Figure()
                    fig2.add_trace(go.Bar(
                        x=overview_df['rok'],
                        y=overview_df['celkem'],
                        name='Počet uchazečů',
                        marker_color='#10b981'
                    ))
                    fig2.update_layout(
                        title="Počet uchazečů",
                        xaxis_title="Rok",
                        yaxis_title="Počet",
                        template="plotly_white",
                        height=350
                    )
                    st.plotly_chart(fig2, use_container_width=True)
                
                st.markdown('</div>', unsafe_allow_html=True)
                
                # POROVNÁNÍ ČJ vs MATEMATIKA
                st.markdown('<div class="detail-section">', unsafe_allow_html=True)
                st.subheader("📐 Porovnání: Český jazyk vs. Matematika")
                
                fig3 = go.Figure()
                fig3.add_trace(go.Scatter(
                    x=overview_df['rok'],
                    y=overview_df['c_procentni_skor'],
                    mode='lines+markers',
                    name='Český jazyk',
                    line=dict(color='#3b82f6', width=3),
                    marker=dict(size=10)
                ))
                fig3.add_trace(go.Scatter(
                    x=overview_df['rok'],
                    y=overview_df['m_procentni_skor'],
                    mode='lines+markers',
                    name='Matematika',
                    line=dict(color='#f59e0b', width=3),
                    marker=dict(size=10)
                ))
                fig3.update_layout(
                    title="Vývoj průměrných skóre jednotlivých předmětů",
                    xaxis_title="Rok",
                    yaxis_title="Skóre",
                    template="plotly_white",
                    height=400,
                    hovermode='x unified'
                )
                st.plotly_chart(fig3, use_container_width=True)
                
                # Textové porovnání
                if len(overview_df) > 1:
                    latest_year = overview_df['rok'].max()
                    latest_data = overview_df[overview_df['rok'] == latest_year].iloc[0]
                    
                    cj_score = latest_data['c_procentni_skor']
                    m_score = latest_data['m_procentni_skor']
                    diff = abs(cj_score - m_score)
                    
                    if cj_score > m_score:
                        st.info(f"💡 V roce {int(latest_year)} měli studenti průměrně o **{diff:.1f} % skóru** lepší výsledky v **českém jazyce** ({cj_score:.1f} b) než v matematice ({m_score:.1f} b).")
                    else:
                        st.info(f"💡 V roce {int(latest_year)} měli studenti průměrně o **{diff:.1f} % skóru** lepší výsledky v **matematice** ({m_score:.1f} b) než v českém jazyce ({cj_score:.1f} b).")
                
                st.markdown('</div>', unsafe_allow_html=True)
                
            # TOP & BOTTOM ŠKOLY
            if schools_df is not None and len(schools_df) > 0:
                st.markdown('<div class="detail-section">', unsafe_allow_html=True)
                st.subheader("🏆 Extremy a zajímavosti")
                
                col_top, col_interesting = st.columns(2)
                
                with col_top:
                    st.markdown("##### 🥇 TOP 5 škol podle skóre")
                    top_5 = schools_df.head(5)
                    for idx, row in top_5.iterrows():
                        st.markdown(f"""
                        <div style="background: linear-gradient(90deg, #eff6ff 0%, #ffffff 100%); padding: 10px; border-radius: 8px; margin-bottom: 8px; border-left: 4px solid #3b82f6;">
                            <div style="font-weight: bold; color: #1e293b;">#{idx+1} {row['nazev']}</div>
                            <div style="font-size: 0.85rem; color: #64748b;">
                                📊 {row['skore']:.1f} % skóru • 📍 {row['misto']} • ✅ {row['uspesnost']:.1f}%
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                
                with col_interesting:
                    # Nejkonkurencnější školy (nejvíce přihlášek na místo)
                    st.markdown("##### 🔥 5 nejkonkurenčnějších škol")
                    st.caption("Školy s nejvyšším poměrem přihlášek na přijaté studenty")
                    
                    # Filtruj školy s alespoň 10 přihláškami a nějakými přijatými
                    valid_schools = schools_df[(schools_df['prihlasek'] >= 10) & (schools_df['prijato'] > 0)].copy()
                    valid_schools['konkurence'] = valid_schools['prihlasek'] / valid_schools['prijato']
                    most_competitive = valid_schools.nlargest(5, 'konkurence')
                    
                    for idx, row in most_competitive.iterrows():
                        st.markdown(f"""
                        <div style="background: linear-gradient(90deg, #fef3c7 0%, #ffffff 100%); padding: 10px; border-radius: 8px; margin-bottom: 8px; border-left: 4px solid #f59e0b;">
                            <div style="font-weight: bold; color: #1e293b;">{row['nazev']}</div>
                            <div style="font-size: 0.85rem; color: #64748b;">
                                🎯 {row['konkurence']:.1f}:1 (přihlášek na místo) • 📊 {row['skore']:.1f} % skóru
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                
                st.markdown('</div>', unsafe_allow_html=True)

            # DISTRIBUCE SKÓRE
            if schools_df is not None and len(schools_df) > 0:
                st.markdown('<div class="detail-section">', unsafe_allow_html=True)
                st.subheader("📊 Distribuce průměrných skóre škol")
                
                # Filtruj školy s validním skóre (> 0)
                valid_scores = schools_df[schools_df['skore'] > 0].copy()
                
                if len(valid_scores) > 0:
                    fig4 = px.histogram(
                        valid_scores,
                        x='skore',
                        nbins=30,
                        title="Jak jsou školy rozloženy podle průměrného skóre?",
                        labels={'skore': 'Průměrné skóre', 'count': 'Počet škol'},
                        color_discrete_sequence=['#3b82f6']
                    )
                    fig4.update_layout(
                        template="plotly_white",
                        height=400,
                        showlegend=False
                    )
                    st.plotly_chart(fig4, use_container_width=True)
                    
                    # Statistiky distribuce
                    col_stat1, col_stat2, col_stat3, col_stat4 = st.columns(4)
                    
                    median_score = valid_scores['skore'].median()
                    q1 = valid_scores['skore'].quantile(0.25)
                    q3 = valid_scores['skore'].quantile(0.75)
                    std_dev = valid_scores['skore'].std()
                    
                    col_stat1.metric("Medián skóre", f"{median_score:.1f} b")
                    col_stat2.metric("1. kvartil (25%)", f"{q1:.1f} b")
                    col_stat3.metric("3. kvartil (75%)", f"{q3:.1f} b")
                    col_stat4.metric("Směrodatná odchylka", f"{std_dev:.1f} b")
                    
                    st.caption(f"ℹ️ Analýza zahrnuje {len(valid_scores)} škol s validními daty (vyloučeny školy s 0 body).")
                else:
                    st.warning("Nedostatek validních dat pro zobrazení distribuce.")
                
                st.markdown('</div>', unsafe_allow_html=True)
                

                
                # MAPA - TOP MĚSTA
                if cities_df is not None and len(cities_df) > 0:
                    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
                    st.subheader("🗺️ TOP 10 měst podle průměrného skóre")
                    
                    top_cities = cities_df.head(10)
                    
                    fig5 = px.bar(
                        top_cities,
                        x='skore',
                        y='misto',
                        orientation='h',
                        title="Která města mají nejlepší průměrné výsledky?",
                        labels={'skore': 'Průměrné skóre', 'misto': 'Město'},
                        color='skore',
                        color_continuous_scale='Blues'
                    )
                    fig5.update_layout(
                        template="plotly_white",
                        height=500,
                        yaxis={'categoryorder': 'total ascending'}
                    )
                    st.plotly_chart(fig5, use_container_width=True)
                    
                    st.markdown('</div>', unsafe_allow_html=True)
                
                # ZAJÍMAVÉ STATISTIKY
                st.markdown('<div class="detail-section">', unsafe_allow_html=True)
                st.subheader("💡 Zajímavá čísla")
                
                col_fact1, col_fact2, col_fact3 = st.columns(3)
                
                # Nejvíce škol v jednom městě
                if cities_df is not None and len(cities_df) > 0:
                    most_schools_city = cities_df.loc[cities_df['pocet_skol'].idxmax()]
                    col_fact1.markdown(f"""
                    <div style="background-color: #f0f9ff; padding: 20px; border-radius: 10px; text-align: center;">
                        <div style="font-size: 2rem;">🏙️</div>
                        <div style="font-size: 1.5rem; font-weight: bold; color: #0369a1;">{int(most_schools_city['pocet_skol'])}</div>
                        <div style="color: #64748b;">škol má</div>
                        <div style="font-weight: bold;">{most_schools_city['misto']}</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Největší škola (nejvíce přihlášek)
                if schools_df is not None and len(schools_df) > 0:
                    biggest_school = schools_df.loc[schools_df['prihlasek'].idxmax()]
                    col_fact2.markdown(f"""
                    <div style="background-color: #fef3c7; padding: 20px; border-radius: 10px; text-align: center;">
                        <div style="font-size: 2rem;">🎓</div>
                        <div style="font-size: 1.5rem; font-weight: bold; color: #d97706;">{int(biggest_school['prihlasek'])}</div>
                        <div style="color: #64748b;">přihlášek dostala</div>
                        <div style="font-weight: bold; font-size: 0.85rem;">{biggest_school['nazev'][:30]}...</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Průměrná úspěšnost napříč všemi školami
                if schools_df is not None and len(schools_df) > 0:
                    avg_success_rate = (schools_df['prijato'].sum() / schools_df['prihlasek'].sum() * 100)
                    col_fact3.markdown(f"""
                    <div style="background-color: #f0fdf4; padding: 20px; border-radius: 10px; text-align: center;">
                        <div style="font-size: 2rem;">✅</div>
                        <div style="font-size: 1.5rem; font-weight: bold; color: #16a34a;">{avg_success_rate:.1f}%</div>
                        <div style="color: #64748b;">průměrná úspěšnost</div>
                        <div style="font-weight: bold;">přijetí celkem</div>
                    </div>
                    """, unsafe_allow_html=True)
                
                st.markdown('</div>', unsafe_allow_html=True)
                
            else:
                st.warning("Pro zvolené roky nejsou data.")
        else:
            st.info("Data nejsou dostupná.")

def school_detail_page():
    """Detailní stránka školy s kompletními statistikami"""
    
    # Sidebar Filters (stejné jako v data_view)
    with st.sidebar:
        st.header("⚙️ Filtry")
        st.markdown("---")
        
        available_years = [2025, 2024]
        selected_years = st.multiselect(
            "📅 Vyberte rok(y):",
            available_years,
            default=[2025, 2024],
            key="detail_year_filter"
        )
        
        st.info("💡 Výběr roku automaticky přepočítá statistiky.")
        
        st.markdown("---")
        if st.button("🧹 Vymazat cache"):
            st.cache_data.clear()
            st.rerun()
    
    # Navigation
    col_back, col_title = st.columns([1, 5])
    with col_back:
        st.button("← Zpět na seznam", on_click=go_back)
    
    # Load data
    raw_df = load_prihlasky_data()
    school_id = st.session_state.selected_school_id
    
    if raw_df is None or school_id is None:
        st.error("Data nejsou k dispozici")
        return
    
    school_detail = get_school_detail_data(raw_df, school_id, selected_years)
    
    if school_detail is None or school_detail.empty:
        st.error("Pro tuto školu nejsou k dispozici data")
        return
    
    # Header s názvem školy
    with col_title:
        school_name = school_detail['nazev_skoly'].mode()[0] if 'nazev_skoly' in school_detail.columns else f"Škola {school_id}"
        st.title(f"🏫 {school_name}")
    
    # INFORMACE O DATECH
    years_text = ", ".join(map(str, sorted(selected_years)))
    if len(selected_years) > 1:
        st.info(f"📊 Zobrazená data jsou agregována za roky: **{years_text}**. Pro zobrazení dat jen za konkrétní rok změňte filtr v bočním menu.")
    else:
        st.info(f"📊 Zobrazená data jsou za rok: **{years_text}**. Pro přidání dalších let změňte filtr v bočním menu.")
    
    # ZÁKLADNÍ INFO
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("📋 Základní informace")
    
    info_cols = st.columns(4)
    
    if 'kraj' in school_detail.columns:
        kraj = school_detail['kraj'].mode()[0] if len(school_detail['kraj'].mode()) > 0 else "N/A"
        info_cols[0].metric("Kraj", kraj)
    
    if 'misto' in school_detail.columns:
        misto = school_detail['misto'].mode()[0] if len(school_detail['misto'].mode()) > 0 else "N/A"
        info_cols[1].metric("Město", misto)
    
    if 'zrizovatel_txt' in school_detail.columns:
        zrizovatel = school_detail['zrizovatel_txt'].mode()[0] if len(school_detail['zrizovatel_txt'].mode()) > 0 else "N/A"
        info_cols[2].metric("Zřizovatel", zrizovatel)
    
    info_cols[3].metric("RED IZO", school_id)
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # STATISTIKY PO LETECH
    # STATISTIKY PO LETECH
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("📊 Statistiky podle roku")

    # Zajisti že prijat je numeric
    if 'prijat' in school_detail.columns:
        school_detail['prijat'] = pd.to_numeric(school_detail['prijat'], errors='coerce').fillna(0)

    yearly_stats = school_detail.groupby('rok').agg({
        'c_m_procentni_skor': 'mean',
        'prijat': 'sum'
    }).reset_index()

    yearly_counts = school_detail.groupby('rok').size().reset_index(name='prihlasek')
    yearly_stats = yearly_stats.merge(yearly_counts, on='rok')

    # Bezpečné dělení
    yearly_stats['uspesnost'] = yearly_stats.apply(
        lambda row: (row['prijat'] / row['prihlasek'] * 100) if row['prihlasek'] > 0 else 0, 
        axis=1
    ).round(1)

    year_cols = st.columns(len(yearly_stats))
    for idx, (_, row) in enumerate(yearly_stats.iterrows()):
        with year_cols[idx]:
            st.markdown(f"### {int(row['rok'])}")
            st.metric("Průměrné skóre", f"{row['c_m_procentni_skor']:.1f}")
            st.metric("Přihlášek", int(row['prihlasek']))
            st.metric("Přijato", int(row['prijat']))
            st.metric("Úspěšnost", f"{row['uspesnost']:.1f}%")

    st.markdown('</div>', unsafe_allow_html=True)
    
    # ROZLOŽENÍ PRIORIT
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("🎯 Rozložení podle priority přihlášky")
    
    priority_stats = school_detail.groupby('priorita').size().reset_index(name='pocet')
    priority_stats = priority_stats.sort_values('priorita')
    
    fig_priority = px.bar(
        priority_stats,
        x='priorita',
        y='pocet',
        title="Kolik uchazečů si školu zapsalo jako 1., 2., 3., atd. volbu",
        labels={'priorita': 'Priorita (pořadí volby)', 'pocet': 'Počet uchazečů'},
        color='pocet',
        color_continuous_scale='Blues'
    )
    fig_priority.update_layout(height=400)
    st.plotly_chart(fig_priority, use_container_width=True)
    
    # Tabulka s procentuálním rozložením
    priority_stats['procento'] = (priority_stats['pocet'] / priority_stats['pocet'].sum() * 100).round(1)
    
    st.markdown("#### Detailní rozložení:")
    for _, row in priority_stats.iterrows():
        st.markdown(f"**{int(row['priorita'])}. volba**: {int(row['pocet'])} uchazečů ({row['procento']}%)")
    
    st.markdown('</div>', unsafe_allow_html=True)
    
   # OBORY
    if 'nazev_oboru' in school_detail.columns:
        st.markdown('<div class="detail-section">', unsafe_allow_html=True)
        st.subheader("📚 Nabízené obory a porovnání let")
        
        # Získáme seznam unikátních oborů
        # Seřadíme podle počtu přihlášek celkem
        obory_counts = school_detail['nazev_oboru'].value_counts().reset_index()
        obory_counts.columns = ['Obor', 'Počet']
        
        for _, row_obor in obory_counts.iterrows():
            nazev_oboru = row_obor['Obor']
            
            # Vyfiltrujeme data JEN pro tento obor
            obor_data = school_detail[school_detail['nazev_oboru'] == nazev_oboru].copy()
            
            # --- 1. ZÁHLAVÍ OBORU ---
            st.markdown(f"#### 🎓 {nazev_oboru}")
            
            # Statická data (bereme nejčastější hodnotu, předpokládáme, že se mezi roky nemění)
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                if 'delka' in obor_data.columns:
                    val = obor_data['delka'].mode()[0] if len(obor_data['delka'].mode()) > 0 else "-"
                    st.caption(f"⏱️ Délka: {val}")
            with col2:
                if 'forma' in obor_data.columns:
                    val = obor_data['forma'].mode()[0] if len(obor_data['forma'].mode()) > 0 else "-"
                    st.caption(f"📖 Forma: {val}")
            with col3:
                if 'cizi_jazyk' in obor_data.columns:
                    val = obor_data['cizi_jazyk'].mode()[0] if len(obor_data['cizi_jazyk'].mode()) > 0 else "-"
                    st.caption(f"🌍 Jazyk: {val}")
            with col4:
                if 'kapacita_oboru' in obor_data.columns:
                    # Kapacita může být v každém roce jiná, vezmeme průměr nebo max
                    kap = pd.to_numeric(obor_data['kapacita_oboru'], errors='coerce').max()
                    st.caption(f"👥 Kapacita: {int(kap) if pd.notna(kap) else '-'}")

            # --- 2. VÝPOČET STATISTIK PO LETECH ---
            # Zajistíme numeric
            if 'prijat' in obor_data.columns:
                obor_data['prijat'] = pd.to_numeric(obor_data['prijat'], errors='coerce').fillna(0)
            
            # Seskupení podle roku
            obor_yearly = obor_data.groupby('rok').agg({
                'c_m_procentni_skor': 'mean',
                'prijat': 'sum'
            }).reset_index()
            
            # Počty přihlášek
            counts = obor_data.groupby('rok').size().reset_index(name='prihlasek')
            obor_yearly = obor_yearly.merge(counts, on='rok')
            
            # Výpočet úspěšnosti
            obor_yearly['uspesnost'] = (obor_yearly['prijat'] / obor_yearly['prihlasek'] * 100).round(1)
            obor_yearly = obor_yearly.sort_values('rok') # Seřadit 2024 -> 2025

            # --- 3. ZOBRAZENÍ POROVNÁNÍ (Tabulka / Sloupce) ---
            st.markdown("###### 📅 Porovnání ročníků:")
            
            # Vytvoříme sloupce dynamicky podle počtu let
            cols = st.columns(len(obor_yearly))
            
            for idx, (_, row_year) in enumerate(obor_yearly.iterrows()):
                rok = int(row_year['rok'])
                prihlasek = int(row_year['prihlasek'])
                prijato = int(row_year['prijat'])
                uspesnost = row_year['uspesnost']
                skore = row_year['c_m_procentni_skor']
                
                with cols[idx]:
                    st.markdown(
                        f"""
                        <div style="background-color: #f8fafc; padding: 10px; border-radius: 8px; border: 1px solid #e2e8f0; text-align: center;">
                            <div style="font-weight: bold; color: #3b82f6; margin-bottom: 5px;">Rok {rok}</div>
                            <div style="font-size: 0.9rem;">📝 Přihlášek: <b>{prihlasek}</b></div>
                            <div style="font-size: 0.9rem;">✅ Přijato: <b>{prijato}</b></div>
                            <div style="font-size: 0.9rem; margin-top: 5px; color: {'green' if uspesnost > 20 else '#d97706'};">
                                📊 Úspěšnost: <b>{uspesnost:.1f} %</b>
                            </div>
                            <div style="font-size: 0.8rem; color: #64748b; margin-top: 5px;">
                                Ø Skóre: {skore:.1f} b
                            </div>
                        </div>
                        """, 
                        unsafe_allow_html=True
                    )

            st.markdown("---")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
# KAPACITY
    if 'kapacita_skoly' in school_detail.columns or 'kapacita_oboru' in school_detail.columns:
        st.markdown('<div class="detail-section">', unsafe_allow_html=True)
        st.subheader("👥 Kapacity a přijatí")
        
        # Změna na 3 sloupce, aby se vešel nový údaj
        cap_cols = st.columns(3)
        
        # 1. Celková kapacita školy (budova - z rejstříku)
        if 'kapacita_skoly' in school_detail.columns:
            kapacity = pd.to_numeric(school_detail['kapacita_skoly'], errors='coerce').dropna()
            if not kapacity.empty:
                kapacita_skoly = int(kapacity.max())
                cap_cols[0].metric("Celková kapacita školy", kapacita_skoly, help="Oficiální kapacita školy z rejstříku.")
        
        # 2. Součet kapacit vypsaných oborů (z rejstříku)
        if 'kapacita_oboru' in school_detail.columns:
            # Identifikace unikátních oborů
            cols_id = ['nazev_oboru']
            if 'kkov' in school_detail.columns:
                cols_id.append('kkov')
            
            # Přidáme kapacitu do klíče pro deduplikaci
            cols_dedup = cols_id + ['kapacita_oboru']
            
            # Získáme unikátní řádky oborů
            unique_obory = school_detail[cols_dedup].drop_duplicates()
            
            # Sečteme kapacity
            suma_kapacit = pd.to_numeric(unique_obory['kapacita_oboru'], errors='coerce').sum()
            
            if suma_kapacit > 0:
                cap_cols[1].metric("Součet kapacit oborů", int(suma_kapacit), help="Součet kapacit všech nabízených oborů v rejstříku.")

        # 3. Počet přijatých studentů (NOVÉ - z dat přihlášek)
        if 'prijat' in school_detail.columns:
            # Sečteme 1 za každého přijatého (pozor, závisí na vybraných letech ve filtru)
            pocet_prijatych = school_detail['prijat'].sum()
            cap_cols[2].metric("Počet přijatých (z dat)", int(pocet_prijatych), help="Kolik uchazečů bylo přijato podle vybraných let.")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    # TREND SKÓRE
    if len(yearly_stats) > 1:
        st.markdown('<div class="detail-section">', unsafe_allow_html=True)
        st.subheader("📈 Vývoj průměrného skóre")
        
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Scatter(
            x=yearly_stats['rok'],
            y=yearly_stats['c_m_procentni_skor'],
            mode='lines+markers',
            name='Průměrné skóre',
            line=dict(color='#3b82f6', width=3),
            marker=dict(size=10)
        ))
        fig_trend.update_layout(
            xaxis_title="Rok",
            yaxis_title="Skóre",
            template="plotly_white",
            height=400
        )
        st.plotly_chart(fig_trend, use_container_width=True)
        
        st.markdown('</div>', unsafe_allow_html=True)


def city_detail_page():
    """Detailní stránka města"""
    
    # Sidebar Filters
    with st.sidebar:
        st.header("⚙️ Filtry")
        st.markdown("---")
        
        available_years = [2025, 2024]
        selected_years = st.multiselect(
            "📅 Vyberte rok(y):",
            available_years,
            default=[2025, 2024],
            key="city_detail_year_filter"
        )
        
        st.info("💡 Výběr roku automaticky přepočítá statistiky.")
        
        st.markdown("---")
        if st.button("🧹 Vymazat cache"):
            st.cache_data.clear()
            st.rerun()
    
    # Navigation
    col_back, col_title = st.columns([1, 5])
    with col_back:
        st.button("← Zpět na seznam", on_click=go_back)
    
    # Load data
    raw_df = load_prihlasky_data()
    city_name = st.session_state.selected_city
    
    if raw_df is None or city_name is None:
        st.error("Data nejsou k dispozici")
        return
    
    city_schools = get_city_detail_data(raw_df, city_name, selected_years)
    
    if city_schools is None or city_schools.empty:
        st.error("Pro toto město nejsou k dispozici data")
        return
    
    # Header
    with col_title:
        st.title(f"📍 {city_name}")
    
    # INFORMACE O DATECH
    years_text = ", ".join(map(str, sorted(selected_years)))
    if len(selected_years) > 1:
        st.info(f"📊 Zobrazená data jsou agregována za roky: **{years_text}**. Pro zobrazení dat jen za konkrétní rok změňte filtr v bočním menu.")
    else:
        st.info(f"📊 Zobrazená data jsou za rok: **{years_text}**. Pro přidání dalších let změňte filtr v bočním menu.")
    
    # ZÁKLADNÍ STATISTIKY
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("📊 Přehled města")
    
    col1, col2, col3, col4 = st.columns(4)
    
    col1.metric("Počet škol", len(city_schools))
    col2.metric("Celkem přihlášek", int(city_schools['prihlasek'].sum()))
    col3.metric("Celkem přijato", int(city_schools['prijato'].sum()))
    
    avg_success = (city_schools['prijato'].sum() / city_schools['prihlasek'].sum() * 100).round(1)
    col4.metric("Průměrná úspěšnost", f"{avg_success}%")
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # TOP 5 ŠKOL DLE SKÓRE
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("🏆 TOP 5 škol podle průměrného skóre")
    
    top_5_score = city_schools.head(5)
    
    for idx, row in top_5_score.iterrows():
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown(f"""
            <div style="background-color: #f8fafc; padding: 1rem; border-radius: 8px; border: 1px solid #e2e8f0; margin-bottom: 0.5rem;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <h4 style="margin:0; color:#1e293b;">#{idx+1} {row['nazev']}</h4>
                        <div style="color:#64748b; font-size:0.9rem; margin-top:5px;">
                            📝 {int(row['prihlasek'])} přihlášek • ✅ {int(row['prijato'])} přijato • {row['uspesnost']:.1f}% úspěšnost
                        </div>
                    </div>
                    <div style="text-align:right;">
                        <div style="font-size:1.5rem; font-weight:bold; color:#3b82f6;">{row['skore']:.1f}</div>
                        <div style="font-size:0.8rem; color:#64748b;">% skóru</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.button(
                "🔍 Detail", 
                key=f"school_detail_{row['redizo']}", 
                use_container_width=True,
                on_click=go_to_page,
                args=('school_detail',),
                kwargs={'school_id': row['redizo']}
            )
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # TOP 5 ŠKOL DLE ÚSPĚŠNOSTI
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("✨ TOP 5 škol podle úspěšnosti přijetí")
    
    top_5_success = city_schools.sort_values('uspesnost', ascending=False).head(5)
    
    for idx, row in top_5_success.iterrows():
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown(f"""
            <div style="background-color: #f0fdf4; padding: 1rem; border-radius: 8px; border: 1px solid #bbf7d0; margin-bottom: 0.5rem;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <h4 style="margin:0; color:#1e293b;">{row['nazev']}</h4>
                        <div style="color:#64748b; font-size:0.9rem; margin-top:5px;">
                            📝 {int(row['prihlasek'])} přihlášek • ✅ {int(row['prijato'])} přijato • {row['skore']:.1f} % skóru průměr
                        </div>
                    </div>
                    <div style="text-align:right;">
                        <div style="font-size:1.5rem; font-weight:bold; color:#10b981;">{row['uspesnost']:.1f}%</div>
                        <div style="font-size:0.8rem; color:#64748b;">úspěšnost</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.button(
                "🔍 Detail", 
                key=f"school_success_{row['redizo']}", 
                use_container_width=True,
                on_click=go_to_page,
                args=('school_detail',),
                kwargs={'school_id': row['redizo']}
            )
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # VŠECHNY ŠKOLY - GRAF
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("📈 Porovnání všech škol")
    
    fig = px.scatter(
        city_schools,
        x='prihlasek',
        y='skore',
        size='prijato',
        hover_data=['nazev', 'uspesnost'],
        title=f"Vztah mezi počtem přihlášek a průměrným skóre (velikost = počet přijatých)",
        labels={'prihlasek': 'Počet přihlášek', 'skore': 'Průměrné skóre'}
    )
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown('</div>', unsafe_allow_html=True)
def quiz_page():
    st.button("← Zpět", on_click=go_back)
    st.title("🔮 Kalkulačka")
    st.write("Zde bude kalkulačka.")

# --- MAIN ---
def main():
    if st.session_state.page == 'home':
        home_page()
    elif st.session_state.page == 'interest_selection':
        interest_selection_page()
    elif st.session_state.page == 'data_view':
        data_view_page()
    elif st.session_state.page == 'school_detail':
        school_detail_page()
    elif st.session_state.page == 'city_detail':  
        city_detail_page()
    elif st.session_state.page == 'quiz':
        quiz_page()

if __name__ == "__main__":
    main()