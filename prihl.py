import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="Statistiky zkoušek ČR",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for white/blue/grey theme
st.markdown("""
<style>
    /* Force light theme */
    [data-testid="stAppViewContainer"] {
        background-color: #f8fafc;
    }
    
    [data-testid="stHeader"] {
        background-color: #ffffff;
    }
    
    [data-testid="stSidebar"] {
        background-color: #ffffff;
    }
    
    /* Main content area */
    .main {
        background-color: #f8fafc;
    }
    
    .main .block-container {
        background-color: #f8fafc;
    }
    
    /* Buttons */
    .stButton>button {
        width: 100%;
        background-color: #3b82f6;
        color: white;
        border: none;
        padding: 1rem 2rem;
        border-radius: 0.5rem;
        font-size: 1.1rem;
        font-weight: 500;
        transition: all 0.3s;
    }
    .stButton>button:hover {
        background-color: #2563eb;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    /* Text colors */
    h1, h2, h3, h4, h5, h6 {
        color: #1e293b !important;
    }
    
    p, span, div {
        color: #1e293b;
    }
    
    /* Metric containers */
    [data-testid="stMetricValue"] {
        color: #1e293b;
    }
    
    /* Cards */
    .stat-card {
        background-color: white;
        padding: 1.5rem;
        border-radius: 0.75rem;
        border: 1px solid #e2e8f0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    
    /* Prediction result box */
    .prediction-result {
        background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        color: white;
        padding: 2rem;
        border-radius: 1rem;
        text-align: center;
        margin: 2rem 0;
        box-shadow: 0 4px 12px rgba(59,130,246,0.3);
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        background-color: #ffffff;
    }
    
    .stTabs [data-baseweb="tab"] {
        color: #64748b;
    }
    
    .stTabs [aria-selected="true"] {
        color: #3b82f6;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'exam_type' not in st.session_state:
    st.session_state.exam_type = None
if 'interest_type' not in st.session_state:
    st.session_state.interest_type = None

# Load prihlasky data
@st.cache_data
def load_prihlasky_data():
    try:
        df = pd.read_parquet('NEW DATA PARQUET/Prihlasky_24_25_komplet_FINAL.parquet')
        return df
    except FileNotFoundError:
        st.warning("Soubor NEW DATA PARQUET/Prihlasky_24_25_komplet_FINAL.parquet nebyl nalezen. Použijí se demonstrační data.")
        return None

# Process prihlasky data
@st.cache_data
def process_prihlasky_data(df):
    df = df.copy()
    if df is None:
        return None, None, None, None
    
    # Convert score columns to numeric
    score_columns = ['c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor']
    for col in score_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Convert prijat columns to numeric (handle 'True', 'False', '1', '2', None)
    for i in range(1, 6):
        prijat_col = f'ss{i}_prijat'
        if prijat_col in df.columns:
            # Convert: 'True'/'1' -> 1, 'False'/'2'/None -> 0
            df[prijat_col] = df[prijat_col].replace({
                'True': 1,
                'False': 0,
                '1': 1,
                '2': 0,
                None: 0
            })
            df[prijat_col] = pd.to_numeric(df[prijat_col], errors='coerce').fillna(0).astype(int)
    
    # Schools statistics - aggregate from ss1 through ss5
    schools_data = []
    for i in range(1, 6):
        redizo_col = f'ss{i}_redizo'
        prijat_col = f'ss{i}_prijat'
        nazev_col = f'ss{i}_nazev_skoly'  # Use full name instead of _zkr
        kraj_col = f'ss{i}_kraj'
        misto_col = f'ss{i}_misto'
        
        if redizo_col in df.columns and 'c_m_procentni_skor' in df.columns:
            # Filter valid data
            valid_data = df[(df[redizo_col].notna()) & (df['c_m_procentni_skor'].notna())].copy()
            
            if len(valid_data) > 0:
                # Count applications per school FIRST
                count_i = valid_data.groupby(redizo_col).size().reset_index(name='celkem_prihlasek')
                
                # Group by school
                agg_dict = {
                    'c_m_procentni_skor': 'mean'
                }
                
                # Add prijat count if column exists
                if prijat_col in valid_data.columns:
                    agg_dict[prijat_col] = 'sum'  # Changed to sum since it's already 0/1
                
                # Add name, kraj, misto if available
                if nazev_col in valid_data.columns:
                    agg_dict[nazev_col] = 'first'
                if kraj_col in valid_data.columns:
                    agg_dict[kraj_col] = 'first'
                if misto_col in valid_data.columns:
                    agg_dict[misto_col] = 'first'
                
                schools_i = valid_data.groupby(redizo_col).agg(agg_dict).reset_index()
                
                # Merge counts - use the ORIGINAL column name
                schools_i = schools_i.merge(count_i, on=redizo_col, how='left')
                
                # NOW rename columns
                rename_dict = {
                    redizo_col: 'redizo',
                    'c_m_procentni_skor': 'prumerne_skore'
                }
                
                if prijat_col in schools_i.columns:
                    rename_dict[prijat_col] = 'prijato'
                
                if nazev_col in schools_i.columns:
                    rename_dict[nazev_col] = 'nazev_skoly'
                if kraj_col in schools_i.columns:
                    rename_dict[kraj_col] = 'kraj'
                if misto_col in schools_i.columns:
                    rename_dict[misto_col] = 'misto'
                
                schools_i = schools_i.rename(columns=rename_dict)
                
                schools_data.append(schools_i)
    
    if schools_data:
        # Combine all school choices
        schools_combined = pd.concat(schools_data, ignore_index=True)
        
        # Aggregate again to combine same schools from different choice positions
        agg_dict_final = {
            'prumerne_skore': 'mean',
            'celkem_prihlasek': 'sum'
        }
        
        if 'prijato' in schools_combined.columns:
            agg_dict_final['prijato'] = 'sum'
        
        if 'nazev_skoly' in schools_combined.columns:
            agg_dict_final['nazev_skoly'] = 'first'
        if 'kraj' in schools_combined.columns:
            agg_dict_final['kraj'] = 'first'
        if 'misto' in schools_combined.columns:
            agg_dict_final['misto'] = 'first'
        
        schools_stats = schools_combined.groupby('redizo').agg(agg_dict_final).reset_index()
        
        # Calculate success rate
        if 'prijato' in schools_stats.columns:
            schools_stats['uspesnost'] = (schools_stats['prijato'] / schools_stats['celkem_prihlasek'] * 100).round(1)
        else:
            schools_stats['uspesnost'] = 0
            schools_stats['prijato'] = 0
        
        schools_stats = schools_stats.sort_values('prumerne_skore', ascending=False).head(50)
    else:
        schools_stats = None
    
    # Year statistics
    year_agg_dict = {
        'c_m_procentni_skor': 'mean',
        'c_procentni_skor': 'mean',
        'm_procentni_skor': 'mean'
    }
    
    if 'ss1_prijat' in df.columns:
        year_agg_dict['ss1_prijat'] = 'sum'  # Changed to sum
    
    year_stats = df.groupby('rok').agg(year_agg_dict).reset_index()
    
    # Add count column
    year_counts = df.groupby('rok').size().reset_index(name='celkem')
    year_stats = year_stats.merge(year_counts, on='rok')
    
    # Rename columns
    col_names = ['rok', 'cm_prumer', 'c_prumer', 'm_prumer']
    if 'ss1_prijat' in year_agg_dict:
        col_names.append('prijato')
    col_names.append('celkem')
    
    year_stats.columns = col_names
    
    if 'prijato' in year_stats.columns:
        year_stats['uspesnost'] = (year_stats['prijato'] / year_stats['celkem'] * 100).round(1)
    else:
        year_stats['uspesnost'] = 0
    
    # Region statistics
    region_data = []
    for i in range(1, 6):
        kraj_col = f'ss{i}_kraj'
        prijat_col = f'ss{i}_prijat'
        redizo_col = f'ss{i}_redizo'
        
        if kraj_col in df.columns and 'c_m_procentni_skor' in df.columns:
            valid_data = df[(df[kraj_col].notna()) & (df['c_m_procentni_skor'].notna())].copy()
            
            if len(valid_data) > 0:
                # Count per region FIRST
                count_i = valid_data.groupby(kraj_col).size().reset_index(name='celkem')
                
                agg_dict_region = {
                    'c_m_procentni_skor': 'mean',
                    redizo_col: 'nunique'
                }
                
                if prijat_col in valid_data.columns:
                    agg_dict_region[prijat_col] = 'sum'  # Changed to sum
                
                region_i = valid_data.groupby(kraj_col).agg(agg_dict_region).reset_index()
                
                # Rename columns BEFORE merge
                rename_dict_region = {
                    kraj_col: 'kraj',
                    'c_m_procentni_skor': 'prumerne_skore',
                    redizo_col: 'pocet_skol'
                }
                
                if prijat_col in region_i.columns:
                    rename_dict_region[prijat_col] = 'prijato'
                
                region_i = region_i.rename(columns=rename_dict_region)
                count_i = count_i.rename(columns={kraj_col: 'kraj'})
                
                # Merge on renamed column
                region_i = region_i.merge(count_i, on='kraj', how='left')
                
                region_data.append(region_i)
    
    if region_data:
        regions_combined = pd.concat(region_data, ignore_index=True)
        
        agg_dict_regions_final = {
            'prumerne_skore': 'mean',
            'pocet_skol': 'max',
            'celkem': 'sum'
        }
        
        if 'prijato' in regions_combined.columns:
            agg_dict_regions_final['prijato'] = 'sum'
        
        regions_stats = regions_combined.groupby('kraj').agg(agg_dict_regions_final).reset_index()
        
        if 'prijato' in regions_stats.columns:
            regions_stats['uspesnost'] = (regions_stats['prijato'] / regions_stats['celkem'] * 100).round(1)
        else:
            regions_stats['uspesnost'] = 0
            regions_stats['prijato'] = 0
        
        regions_stats = regions_stats.sort_values('prumerne_skore', ascending=False)
    else:
        regions_stats = None
    
    # Score distribution
    score_dist = df[['c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor']].describe()
    
    return schools_stats, year_stats, regions_stats, score_dist


# Přidej tuto funkci hned po process_prihlasky_data():

@st.cache_data
def process_prihlasky_data_by_city(df):
    """Process data aggregated by city (misto) instead of kraj"""
    df = df.copy()
    if df is None:
        return None
    
    # Convert score columns to numeric
    score_columns = ['c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor']
    for col in score_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Convert prijat columns
    for i in range(1, 6):
        prijat_col = f'ss{i}_prijat'
        if prijat_col in df.columns:
            df[prijat_col] = df[prijat_col].replace({
                'True': 1, 'False': 0, '1': 1, '2': 0, None: 0
            })
            df[prijat_col] = pd.to_numeric(df[prijat_col], errors='coerce').fillna(0).astype(int)
    
    # City statistics
    city_data = []
    for i in range(1, 6):
        misto_col = f'ss{i}_misto'
        kraj_col = f'ss{i}_kraj'
        prijat_col = f'ss{i}_prijat'
        redizo_col = f'ss{i}_redizo'
        
        if misto_col in df.columns and 'c_m_procentni_skor' in df.columns:
            valid_data = df[(df[misto_col].notna()) & (df['c_m_procentni_skor'].notna())].copy()
            
            if len(valid_data) > 0:
                # Count per city
                count_i = valid_data.groupby(misto_col).size().reset_index(name='celkem')
                
                agg_dict_city = {
                    'c_m_procentni_skor': 'mean',
                    redizo_col: 'nunique'
                }
                
                if kraj_col in valid_data.columns:
                    agg_dict_city[kraj_col] = 'first'
                
                if prijat_col in valid_data.columns:
                    agg_dict_city[prijat_col] = 'sum'
                
                city_i = valid_data.groupby(misto_col).agg(agg_dict_city).reset_index()
                
                # Rename columns
                rename_dict_city = {
                    misto_col: 'misto',
                    'c_m_procentni_skor': 'prumerne_skore',
                    redizo_col: 'pocet_skol'
                }
                
                if kraj_col in city_i.columns:
                    rename_dict_city[kraj_col] = 'kraj'
                
                if prijat_col in city_i.columns:
                    rename_dict_city[prijat_col] = 'prijato'
                
                city_i = city_i.rename(columns=rename_dict_city)
                count_i = count_i.rename(columns={misto_col: 'misto'})
                
                city_i = city_i.merge(count_i, on='misto', how='left')
                city_data.append(city_i)
    
    if city_data:
        cities_combined = pd.concat(city_data, ignore_index=True)
        
        agg_dict_cities_final = {
            'prumerne_skore': 'mean',
            'pocet_skol': 'max',
            'celkem': 'sum'
        }
        
        if 'kraj' in cities_combined.columns:
            agg_dict_cities_final['kraj'] = 'first'
        
        if 'prijato' in cities_combined.columns:
            agg_dict_cities_final['prijato'] = 'sum'
        
        cities_stats = cities_combined.groupby('misto').agg(agg_dict_cities_final).reset_index()
        
        if 'prijato' in cities_stats.columns:
            cities_stats['uspesnost'] = (cities_stats['prijato'] / cities_stats['celkem'] * 100).round(1)
        else:
            cities_stats['uspesnost'] = 0
            cities_stats['prijato'] = 0
        
        cities_stats = cities_stats.sort_values('prumerne_skore', ascending=False)
        return cities_stats
    
    return None
# Mock data
def get_mock_data():
    years = [2020, 2021, 2022, 2023, 2024]
    
    year_stats = pd.DataFrame({
        'Rok': years,
        'Průměrné skóre': [76.2, 78.1, 79.5, 80.3, 81.7],
        'Účastníci': [45230, 47850, 49120, 50340, 51890],
        'Úspěšnost (%)': [82.5, 84.3, 85.7, 86.2, 87.4]
    })
    
    schools = pd.DataFrame({
        'Škola': ['Gymnázium Praha 1', 'Gymnázium Brno', 'Střední škola Ostrava', 'Gymnázium Plzeň', 'Střední škola Liberec'],
        'Lokalita': ['Praha', 'Brno', 'Ostrava', 'Plzeň', 'Liberec'],
        'Průměrné skóre': [85.3, 82.7, 78.5, 81.2, 76.8],
        'Počet studentů': [245, 198, 312, 176, 203]
    })
    
    locations = pd.DataFrame({
        'Město': ['Praha', 'Brno', 'Ostrava', 'Plzeň', 'Liberec'],
        'Kraj': ['Hlavní město Praha', 'Jihomoravský kraj', 'Moravskoslezský kraj', 'Plzeňský kraj', 'Liberecký kraj'],
        'Průměrné skóre': [83.5, 81.2, 78.9, 80.1, 77.5],
        'Počet škol': [45, 32, 28, 18, 15]
    })
    
    tasks = pd.DataFrame({
        'Číslo úlohy': [1, 2, 3, 4, 5],
        'Předmět': ['Matematika', 'Matematika', 'Český jazyk', 'Český jazyk', 'Angličtina'],
        'Obtížnost': ['Střední', 'Těžká', 'Lehká', 'Střední', 'Střední'],
        'Úspěšnost (%)': [72.5, 45.8, 88.3, 65.2, 71.4],
        'Správná odpověď': ['B', 'C', 'A', 'D', 'B']
    })
    
    return year_stats, schools, locations, tasks

# Navigation functions
def go_to_page(page_name, exam_type=None, interest_type=None):
    st.session_state.page = page_name
    if exam_type:
        st.session_state.exam_type = exam_type
    if interest_type:
        st.session_state.interest_type = interest_type
    st.rerun()

def go_back():
    if st.session_state.page == 'data_view':
        st.session_state.page = 'interest_selection'
    elif st.session_state.page == 'interest_selection':
        st.session_state.page = 'home'
        st.session_state.exam_type = None
    elif st.session_state.page == 'quiz':
        st.session_state.page = 'interest_selection'
    st.rerun()

# Page 1: Home - Choose exam type
def home_page():
    st.title("📊 Statistiky zkoušek ČR")
    st.markdown("<br>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("### Vyberte typ dat, která chcete analyzovat")
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("🎓 Maturitní zkoušky", key="mat", use_container_width=True):
            go_to_page('interest_selection', 'maturitni')
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("📚 Přijímací zkoušky", key="prij", use_container_width=True):
            go_to_page('interest_selection', 'prijimaci')
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        if st.button("📋 Data z přihlášek", key="prihl", use_container_width=True):
            go_to_page('interest_selection', 'prihlasky')

# Page 2: Interest Selection
def interest_selection_page():
    st.button("← Zpět", on_click=go_back, key="back1")
    
    st.title(f"{'🎓 Maturitní zkoušky' if st.session_state.exam_type == 'maturitni' else '📚 Přijímací zkoušky' if st.session_state.exam_type == 'prijimaci' else '📋 Data z přihlášek'}")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("## Co vás zajímá?")
        st.markdown("<br>", unsafe_allow_html=True)
        
        # Main data exploration options
        st.markdown("#### 📊 Prohlížení statistik")
        
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("📍 Lokality", use_container_width=True):
                go_to_page('data_view', interest_type='locations')
            # Only show Tasks for maturitni and prijimaci, NOT for prihlasky
            if st.session_state.exam_type != 'prihlasky':
                if st.button("📝 Úlohy a jejich řešení", use_container_width=True):
                    go_to_page('data_view', interest_type='tasks')
        with col_b:
            if st.button("🏫 Školy", use_container_width=True):
                go_to_page('data_view', interest_type='schools')
            if st.button("📈 Celkový přehled", use_container_width=True):
                go_to_page('data_view', interest_type='overview')
        
        st.markdown("<br><br>", unsafe_allow_html=True)
        
        # Quiz/Prediction section
        st.markdown("#### 🎯 Predikce a analýza")
        
        if st.button("🔮 Kalkulačka bodů a percentilů", use_container_width=True):
            go_to_page('quiz', interest_type='calculator')

# Page 3: Data View
def data_view_page():
    st.button("← Zpět", on_click=go_back, key="back2")
    
    year_stats, schools, locations, tasks = get_mock_data()
    
    interest = st.session_state.interest_type
    exam_type = st.session_state.exam_type
    
    # Load prihlasky data if needed
    prihlasky_df = None
    prihlasky_schools = None
    prihlasky_years = None
    prihlasky_scores = None
    prihlasky_regions = None
    
    if exam_type == 'prihlasky':
        prihlasky_df = load_prihlasky_data()
        if prihlasky_df is not None:
            prihlasky_schools, prihlasky_years, prihlasky_regions, prihlasky_scores = process_prihlasky_data(prihlasky_df)
    
    # Sidebar for year selection
    with st.sidebar:
        st.markdown("### 📅 Filtry")
        if exam_type == 'prihlasky' and prihlasky_years is not None:
            available_years = prihlasky_years['rok'].unique().tolist()
            selected_years = st.multiselect(
                "Vyberte rok/roky",
                available_years,
                default=[max(available_years)] if available_years else []
            )
        else:
            selected_years = st.multiselect(
                "Vyberte rok/roky",
                [2020, 2021, 2022, 2023, 2024],
                default=[2024]
            )
    
    # Overview
    if interest == 'overview':
        st.title("📈 Celkový přehled")
        
        if exam_type == 'prihlasky' and prihlasky_years is not None:
            # Real prihlasky data
            latest_year_data = prihlasky_years.iloc[-1]
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Rok", int(latest_year_data['rok']))
            with col2:
                st.metric("Průměrné skóre ČJ+M", f"{latest_year_data['cm_prumer']:.1f}%")
            with col3:
                st.metric("Celkem uchazečů", f"{int(latest_year_data['celkem']):,}")
            with col4:
                st.metric("Úspěšnost", f"{latest_year_data['uspesnost']:.1f}%")
            
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Trend over years
            filtered_years = prihlasky_years[prihlasky_years['rok'].isin(selected_years)]
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=filtered_years['rok'], y=filtered_years['cm_prumer'],
                                    mode='lines+markers', name='Průměr ČJ+M',
                                    line=dict(color='#3b82f6', width=3),
                                    marker=dict(size=8)))
            fig.add_trace(go.Scatter(x=filtered_years['rok'], y=filtered_years['c_prumer'],
                                    mode='lines+markers', name='Průměr ČJ',
                                    line=dict(color='#10b981', width=3),
                                    marker=dict(size=8)))
            fig.add_trace(go.Scatter(x=filtered_years['rok'], y=filtered_years['m_prumer'],
                                    mode='lines+markers', name='Průměr M',
                                    line=dict(color='#f59e0b', width=3),
                                    marker=dict(size=8)))
            fig.update_layout(title="Vývoj výsledků v čase", 
                             xaxis_title="Rok", yaxis_title="Procentní skóre",
                             template="plotly_white",
                             height=400)
            st.plotly_chart(fig, use_container_width=True)
            
            # Success rate trend
            fig2 = go.Figure()
            fig2.add_trace(go.Bar(x=filtered_years['rok'], y=filtered_years['uspesnost'],
                                 marker=dict(color='#3b82f6')))
            fig2.update_layout(title="Úspěšnost přijetí v čase", 
                              xaxis_title="Rok", yaxis_title="Úspěšnost (%)",
                              template="plotly_white",
                              height=300)
            st.plotly_chart(fig2, use_container_width=True)
            
            # Data table
            st.markdown("### 📊 Detailní data")
            st.dataframe(filtered_years, use_container_width=True)
            
            # Score distribution
            if prihlasky_scores is not None:
                st.markdown("### 📊 Rozložení skóre")
                st.dataframe(prihlasky_scores, use_container_width=True)
        else:
            # Mock data for other exam types
            latest_year = year_stats[year_stats['Rok'] == 2024].iloc[0]
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Rok", "2024")
            with col2:
                st.metric("Průměrné skóre", f"{latest_year['Průměrné skóre']}%")
            with col3:
                st.metric("Celkem účastníků", f"{latest_year['Účastníci']:,}")
            with col4:
                st.metric("Úspěšnost", f"{latest_year['Úspěšnost (%)']}%")
            
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Trend over years
            filtered_stats = year_stats[year_stats['Rok'].isin(selected_years)]
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=filtered_stats['Rok'], y=filtered_stats['Průměrné skóre'],
                                    mode='lines+markers', name='Průměrné skóre',
                                    line=dict(color='#3b82f6', width=3),
                                    marker=dict(size=8)))
            fig.add_trace(go.Scatter(x=filtered_stats['Rok'], y=filtered_stats['Úspěšnost (%)'],
                                    mode='lines+markers', name='Úspěšnost (%)',
                                    line=dict(color='#10b981', width=3),
                                    marker=dict(size=8)))
            fig.update_layout(title="Vývoj výsledků v čase", 
                             xaxis_title="Rok", yaxis_title="Hodnota",
                             template="plotly_white",
                             height=400)
            st.plotly_chart(fig, use_container_width=True)
            
            # Data table
            st.markdown("### 📊 Detailní data")
            st.dataframe(filtered_stats, use_container_width=True)
    
    # Schools
    # Schools
# Schools
    elif interest == 'schools':
        st.title("🏫 Statistiky škol")
        
        if exam_type == 'prihlasky' and prihlasky_schools is not None:
            # Determine score type
            max_score = prihlasky_schools['prumerne_skore'].max()
            is_percentage = max_score <= 100
            score_label = "%" if is_percentage else " bodů"
            score_max = 100 if is_percentage else 200
            
            # Add search functionality
            st.markdown("### 🔍 Vyhledat školu")
            
            # Get all unique school names
            all_schools = prihlasky_schools.copy()
            if 'nazev_skoly' in all_schools.columns:
                school_names = all_schools['nazev_skoly'].dropna().unique().tolist()
                school_names.sort()
                
                search_term = st.text_input("Zadejte název školy", placeholder="Např: Gymnázium, Praha, Brno...")
                
                # Filter schools based on search
                if search_term:
                    filtered_schools = all_schools[
                        all_schools['nazev_skoly'].str.contains(search_term, case=False, na=False)
                    ]
                    
                    if len(filtered_schools) > 0:
                        st.markdown(f"### 🎯 Nalezeno {len(filtered_schools)} škol")
                        
                        for idx, row in filtered_schools.iterrows():
                            with st.expander(f"📚 {row['nazev_skoly']}"):
                                col1, col2, col3, col4 = st.columns(4)
                                
                                with col1:
                                    st.metric("Průměrné skóre", f"{row['prumerne_skore']:.1f}{score_label}")
                                with col2:
                                    st.metric("Přijato", int(row['prijato']))
                                with col3:
                                    st.metric("Celkem přihlášek", int(row['celkem_prihlasek']))
                                with col4:
                                    st.metric("Úspěšnost", f"{row['uspesnost']:.1f}%")
                                
                                # Show location info
                                location_parts = []
                                if 'misto' in row and pd.notna(row['misto']):
                                    location_parts.append(f"📍 Město: {row['misto']}")
                                if 'kraj' in row and pd.notna(row['kraj']):
                                    location_parts.append(f"🗺️ Kraj: {row['kraj']}")
                                if 'redizo' in row and pd.notna(row['redizo']):
                                    location_parts.append(f"🔢 RED_IZO: {int(row['redizo'])}")
                                
                                if location_parts:
                                    st.info(" | ".join(location_parts))
                                
                                # Normalize progress bar
                                progress_value = min(row['prumerne_skore'] / score_max, 1.0)
                                st.progress(progress_value)
                    else:
                        st.warning(f"Nenalezeny žádné školy odpovídající hledání '{search_term}'")
            
            st.markdown("---")
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Real prihlasky data - TOP 20
            st.markdown("### 🏆 Top 20 škol podle průměrného skóre")
            st.caption(f"Školy seřazené podle průměrného skóre uchazečů (maximum: {max_score:.1f}{score_label})")
            
            schools_to_show = prihlasky_schools.head(20)
            
            # Bar chart - use school names if available
            if 'nazev_skoly' in schools_to_show.columns:
                top_10 = schools_to_show.head(10).copy()
                # Truncate long names for chart
                top_10['nazev_short'] = top_10['nazev_skoly'].str[:40]
                fig = px.bar(top_10, x='nazev_short', y='prumerne_skore',
                            color='prumerne_skore',
                            color_continuous_scale=['#93c5fd', '#3b82f6', '#1e40af'],
                            title="Top 10 škol podle průměrného skóre uchazečů",
                            labels={'nazev_short': 'Škola', 'prumerne_skore': f'Průměrné skóre ({score_label})'})
            else:
                fig = px.bar(schools_to_show.head(10), x='redizo', y='prumerne_skore',
                            color='prumerne_skore',
                            color_continuous_scale=['#93c5fd', '#3b82f6', '#1e40af'],
                            title="Top 10 škol podle průměrného skóre uchazečů",
                            labels={'redizo': 'IZO školy', 'prumerne_skore': f'Průměrné skóre ({score_label})'})
            fig.update_layout(template="plotly_white", height=400, xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)
            
            # School cards
            for idx, row in schools_to_show.iterrows():
                with st.container():
                    col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
                    with col1:
                        if 'nazev_skoly' in row and pd.notna(row['nazev_skoly']):
                            st.markdown(f"**{row['nazev_skoly']}**")
                        else:
                            st.markdown(f"**Škola IZO: {int(row['redizo'])}**")
                        
                        # Show location info
                        location_parts = []
                        if 'misto' in row and pd.notna(row['misto']):
                            location_parts.append(f"📍 {row['misto']}")
                        if 'kraj' in row and pd.notna(row['kraj']):
                            location_parts.append(f"🗺️ {row['kraj']}")
                        if location_parts:
                            st.caption(" | ".join(location_parts))
                    with col2:
                        st.metric("Průměrné skóre", f"{row['prumerne_skore']:.1f}{score_label}")
                    with col3:
                        st.metric("Přijato", int(row['prijato']))
                    with col4:
                        st.metric("Úspěšnost", f"{row['uspesnost']:.1f}%")
                    
                    # Normalize progress bar
                    progress_value = min(row['prumerne_skore'] / score_max, 1.0)
                    st.progress(progress_value)
                    st.markdown("---")
        else:
            # Mock data
            schools_sorted = schools.sort_values('Průměrné skóre', ascending=False)
            
            # Bar chart
            fig = px.bar(schools_sorted, x='Škola', y='Průměrné skóre',
                        color='Průměrné skóre',
                        color_continuous_scale=['#93c5fd', '#3b82f6', '#1e40af'],
                        title="Porovnání škol podle průměrného skóre")
            fig.update_layout(template="plotly_white", height=400)
            st.plotly_chart(fig, use_container_width=True)
            
            # School cards
            st.markdown("### 🏆 Žebříček škol")
            for idx, row in schools_sorted.iterrows():
                with st.container():
                    col1, col2, col3 = st.columns([2, 1, 1])
                    with col1:
                        st.markdown(f"**{row['Škola']}**")
                        st.caption(f"📍 {row['Lokalita']}")
                    with col2:
                        st.metric("Průměr", f"{row['Průměrné skóre']}%")
                    with col3:
                        st.metric("Studenti", row['Počet studentů'])
                    st.progress(row['Průměrné skóre'] / 100)
                    st.markdown("---")
    
    # Locations
    # Locations
        # Locations
    elif interest == 'locations':
        st.title("📍 Statistiky lokalit")

        if exam_type == 'prihlasky' and prihlasky_df is not None:
            # Real prihlasky data - by cities (misto)
            prihlasky_cities = process_prihlasky_data_by_city(prihlasky_df)
            
            if prihlasky_cities is not None:
                # IMPORTANT: Sort by score descending and reset index
                prihlasky_cities = prihlasky_cities.sort_values('prumerne_skore', ascending=False).reset_index(drop=True)
                
                # Show top cities
                top_cities = prihlasky_cities.head(20)
                
                # Determine if scores are in percentage (0-100) or points (0-200)
                max_score = top_cities['prumerne_skore'].max()
                score_label = "%"
                score_max = 200
                
                # Bar chart
                fig = px.bar(top_cities.head(15), x='misto', y='prumerne_skore',
                            color='prumerne_skore',
                            color_continuous_scale='Blues',
                            title="Top 15 měst podle průměrného skóre",
                            labels={'misto': 'Město', 'prumerne_skore': f'Průměrné skóre ({score_label})'})
                fig.update_layout(template="plotly_white", height=400, xaxis_tickangle=-45)
                st.plotly_chart(fig, use_container_width=True)
                
                # City details
                st.markdown("### 🗺️ Detailní statistiky měst")
                st.caption(f"Data seřazena podle průměrného skóre (maximum: {max_score:.1f}{score_label})")
                
                col1, col2 = st.columns(2)
                for idx, row in top_cities.iterrows():
                    with col1 if idx % 2 == 0 else col2:
                        with st.container():
                            # Add rank number
                            st.markdown(f"### #{idx + 1} {row['misto']}")
                            if 'kraj' in row and pd.notna(row['kraj']):
                                st.caption(f"Kraj: {row['kraj']}")
                            
                            col_a, col_b = st.columns(2)
                            with col_a:
                                st.metric("Průměrné skóre", f"{row['prumerne_skore']:.1f}{score_label}")
                                st.metric("Počet škol", int(row['pocet_skol']))
                            with col_b:
                                st.metric("Celkem přihlášek", f"{int(row['celkem']):,}")
                                st.metric("Úspěšnost", f"{row['uspesnost']:.1f}%")
                            
                            # Normalize progress bar to 0-1 range
                            progress_value = min(row['prumerne_skore'] / score_max, 1.0)
                            st.progress(progress_value)
                            st.markdown("---")
            else:
                st.info("Data podle měst nejsou k dispozici")
        else:
            # Mock data
            fig = px.bar(locations, x='Město', y='Průměrné skóre',
                        color='Průměrné skóre',
                        color_continuous_scale='Blues',
                        title="Průměrné skóre podle měst")
            fig.update_layout(template="plotly_white", height=400)
            st.plotly_chart(fig, use_container_width=True)
            
            # Location details
            col1, col2 = st.columns(2)
            for idx, row in locations.iterrows():
                with col1 if idx % 2 == 0 else col2:
                    with st.container():
                        st.markdown(f"### {row['Město']}")
                        st.caption(row['Kraj'])
                        st.metric("Průměrné skóre", f"{row['Průměrné skóre']}%")
                        st.metric("Počet škol", row['Počet škol'])
                        st.markdown("---")
        # Tasks - only for maturitni and prijimaci
    elif interest == 'tasks':
        st.title("📝 Úlohy a jejich řešení")
        
        # Task selector
        col1, col2 = st.columns(2)
        with col1:
            selected_year_task = st.selectbox("Vyberte rok", [2024, 2023, 2022, 2021, 2020])
        with col2:
            selected_task_num = st.selectbox("Číslo úlohy", list(range(1, 11)))
        
        # Get task data (using mock data)
        if selected_task_num <= len(tasks):
            task = tasks.iloc[selected_task_num - 1]
            
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Task info
            col1, col2, col3 = st.columns(3)
            with col1:
                st.info(f"**Předmět:** {task['Předmět']}")
            with col2:
                difficulty_color = "🟢" if task['Obtížnost'] == 'Lehká' else "🟡" if task['Obtížnost'] == 'Střední' else "🔴"
                st.info(f"**Obtížnost:** {difficulty_color} {task['Obtížnost']}")
            with col3:
                st.success(f"**Správná odpověď:** {task['Správná odpověď']}")
            
            # PDF placeholder
            st.markdown("### 📄 Zadání úlohy")
            with st.container():
                st.markdown("""
                <div style='background-color: #f1f5f9; padding: 3rem; border-radius: 0.5rem; 
                            border: 2px dashed #cbd5e1; text-align: center;'>
                    <p style='color: #64748b; font-size: 1.1rem;'>📄 PDF zadání úlohy</p>
                    <p style='color: #94a3b8;'>Klikněte pro zobrazení</p>
                </div>
                """, unsafe_allow_html=True)
            
            st.markdown("<br>", unsafe_allow_html=True)
            
            # Success rate
            st.markdown("### 📊 Statistika úspěšnosti")
            col1, col2 = st.columns([1, 3])
            with col1:
                st.metric("Úspěšnost", f"{task['Úspěšnost (%)']}%")
            with col2:
                st.progress(task['Úspěšnost (%)'] / 100)
            
            # AI Explanation
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("✨ Zobrazit AI řešení a vysvětlení", use_container_width=True):
                st.markdown("---")
                st.markdown("### 🤖 AI Řešení")
                
                with st.container():
                    st.markdown("""
                    <div style='background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%); 
                                padding: 2rem; border-radius: 1rem; border: 1px solid #93c5fd;'>
                    """, unsafe_allow_html=True)
                    
                    st.markdown("#### 📝 Postup řešení:")
                    st.markdown("""
                    1. **Analýza zadání** - Přečtěte si pozorně zadání a identifikujte klíčové informace
                    2. **Vyloučení odpovědí** - Analyzujte možnosti A, B, C, D a vyloučte nesprávné
                    3. **Aplikace znalostí** - Použijte relevantní vzorce nebo pravidla
                    4. **Výpočet** - Proveďte potřebné výpočty nebo logickou dedukci
                    5. **Ověření** - Zkontrolujte výsledek a porovnejte se správnou odpovědí
                    """)
                    
                    st.info(f"💡 **Správná odpověď je {task['Správná odpověď']}**. Tato úloha testuje znalosti z předmětu {task['Předmět']}.")
                    
                    st.warning("**Tip:** Pro úspěšné řešení podobných úloh je důležité procvičovat pravidelně a zaměřit se na pochopení principů.")
                    
                    st.markdown("</div>", unsafe_allow_html=True)
        
        # Task comparison
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("### 📊 Porovnání úloh podle úspěšnosti")
        fig = px.bar(tasks, x='Číslo úlohy', y='Úspěšnost (%)',
                    color='Obtížnost',
                    color_discrete_map={'Lehká': '#10b981', 'Střední': '#f59e0b', 'Těžká': '#ef4444'},
                    title="Úspěšnost řešení jednotlivých úloh")
        fig.update_layout(template="plotly_white", height=400)
        st.plotly_chart(fig, use_container_width=True)

# Page 4: Quiz/Calculator
def quiz_page():
    st.button("← Zpět", on_click=go_back, key="back3")
    
    st.title("🔮 Kalkulačka bodů a percentilů")
    
    year_stats, schools, locations, tasks = get_mock_data()
    
    # Load prihlasky data if available
    exam_type = st.session_state.exam_type
    prihlasky_df = None
    if exam_type == 'prihlasky':
        prihlasky_df = load_prihlasky_data()
    
    tab1, tab2 = st.tabs(["📍 Predikce bodů", "📊 Analýza percentilu"])
    
    # Tab 1: Predict points based on location/school
    with tab1:
        st.markdown("### Odhadněte své pravdě podobné bodové skóre")
        st.caption("Na základě vaší lokality a školy vypočítáme odhadované bodové skóre")
        
        col1, col2 = st.columns(2)
        with col1:
            selected_location = st.selectbox("Vyberte lokalitu", locations['Město'].tolist())
            study_hours = st.slider("Hodin studia týdně", 0, 40, 15)
        with col2:
            selected_school = st.selectbox("Vyberte školu", schools['Škola'].tolist())
            prev_grades = st.slider("Průměr z minulých let (1-5)", 1.0, 5.0, 2.0, 0.1)
        
        if st.button("🎯 Vypočítat predikci", use_container_width=True):
            # Mock calculation
            location_avg = locations[locations['Město'] == selected_location]['Průměrné skóre'].values[0]
            school_avg = schools[schools['Škola'] == selected_school]['Průměrné skóre'].values[0]
            
            # Simple prediction formula
            base_score = (location_avg + school_avg) / 2
            study_bonus = min(study_hours / 2, 10)
            grade_factor = (5 - prev_grades) * 2
            
            predicted_score = min(base_score + study_bonus + grade_factor, 100)
            percentile = min(predicted_score * 0.9, 99)
            
            st.markdown(f"""
            <div class='prediction-result'>
                <h2 style='color: white; margin: 0;'>Vaše odhadované skóre</h2>
                <h1 style='color: white; font-size: 4rem; margin: 1rem 0;'>{predicted_score:.1f} bodů</h1>
                <p style='font-size: 1.2rem; margin: 0;'>To je přibližně {percentile:.0f}. percentil</p>
            </div>
            """, unsafe_allow_html=True)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Lokalita průměr", f"{location_avg}%")
            with col2:
                st.metric("Škola průměr", f"{school_avg}%")
            with col3:
                st.metric("Váš potenciál", f"+{study_bonus + grade_factor:.1f}%")
            
            st.success("💡 **Tip:** Zvýšením týdenních hodin studia můžete své skóre ještě zlepšit!")
    
    # Tab 2: Analyze percentile from points
    with tab2:
        st.markdown("### Zjistěte své umístění")
        st.caption("Zadejte své bodové skóre a zjistěte, v jakém percentilu se nacházíte")
        
        col1, col2 = st.columns(2)
        with col1:
            score_input = st.number_input("Vaše bodové skóre (%)", 0, 100, 75)
            if exam_type == 'prihlasky' and prihlasky_df is not None:
                available_years = sorted(prihlasky_df['rok'].unique().tolist(), reverse=True)
                exam_year = st.selectbox("Rok zkoušky", available_years)
            else:
                exam_year = st.selectbox("Rok zkoušky", [2024, 2023, 2022, 2021, 2020])
        with col2:
            task_specific = st.checkbox("Analýza konkrétní úlohy")
            if task_specific:
                task_num = st.selectbox("Číslo úlohy", list(range(1, 11)))
        
        if st.button("📊 Analyzovat pozici", use_container_width=True):
            # Calculate percentile from real data if available
            if exam_type == 'prihlasky' and prihlasky_df is not None:
                year_data = prihlasky_df[prihlasky_df['rok'] == exam_year]
                if len(year_data) > 0:
                    # Calculate actual percentile
                    all_scores = year_data['c_m_procentni_skor'].dropna()
                    percentile = (all_scores < score_input).sum() / len(all_scores) * 100
                    avg_score = all_scores.mean()
                    
                    # Top 10% threshold
                    top_10_threshold = all_scores.quantile(0.90)
                else:
                    percentile = min(score_input * 0.92, 99)
                    avg_score = 75
                    top_10_threshold = 90
            else:
                # Mock percentile calculation
                percentile = min(score_input * 0.92, 99)
                avg_score = year_stats[year_stats['Rok'] == exam_year]['Průměrné skóre'].values[0]
                top_10_threshold = 90
            
            # Determine region likelihood
            if score_input > 82:
                likely_region = "Praha"
                region_prob = 75
            elif score_input > 79:
                likely_region = "Brno"
                region_prob = 68
            else:
                likely_region = "Ostrava"
                region_prob = 60
            
            st.markdown(f"""
            <div class='prediction-result'>
                <h2 style='color: white; margin: 0;'>Váš percentil</h2>
                <h1 style='color: white; font-size: 4rem; margin: 1rem 0;'>{percentile:.0f}.</h1>
                <p style='font-size: 1.2rem; margin: 0;'>Jste lepší než {percentile:.0f}% uchazečů</p>
            </div>
            """, unsafe_allow_html=True)
            
            col1, col2 = st.columns(2)
            with col1:
                st.info(f"**Pravděpodobná region:** {likely_region} ({region_prob}% shoda)")
            with col2:
                if score_input > 80:
                    st.success("✅ Vynikající výsledek!")
                elif score_input > 65:
                    st.info("📈 Dobrý výsledek")
                else:
                    st.warning("💪 Prostor pro zlepšení")
            
            # Comparison chart
            st.markdown("### 📊 Vaše pozice v kontextu")
            comparison_data = pd.DataFrame({
                'Kategorie': ['Celostátní průměr', 'Váš výsledek', 'Top 10%'],
                'Skóre': [avg_score, score_input, top_10_threshold]
            })
            fig = px.bar(comparison_data, x='Kategorie', y='Skóre',
                        color='Skóre',
                        color_continuous_scale='Blues')
            fig.update_layout(template="plotly_white", height=300, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
            
            # Show score distribution if real data available
            if exam_type == 'prihlasky' and prihlasky_df is not None and len(year_data) > 0:
                st.markdown("### 📊 Rozložení skóre v populaci")
                fig_dist = px.histogram(year_data, x='c_m_procentni_skor', 
                                       nbins=50,
                                       labels={'c_m_procentni_skor': 'Procentní skóre ČJ+M'},
                                       title=f"Rozložení skóre v roce {exam_year}")
                # Add vertical line for user's score
                fig_dist.add_vline(x=score_input, line_dash="dash", line_color="red",
                                  annotation_text="Vaše skóre")
                fig_dist.update_layout(template="plotly_white", height=300)
                st.plotly_chart(fig_dist, use_container_width=True)

# Main app routing
def main():
    if st.session_state.page == 'home':
        home_page()
    elif st.session_state.page == 'interest_selection':
        interest_selection_page()
    elif st.session_state.page == 'data_view':
        data_view_page()
    elif st.session_state.page == 'quiz':
        quiz_page()

if __name__ == "__main__":
    main()