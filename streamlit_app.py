import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import unicodedata
import numpy as np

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
    }
    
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
    if city is not None:  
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
    """Načte surová data z Parquetu - Přihlášky."""
    try:
        df = pd.read_parquet('Prihlasky_24_25_ENRICHED.parquet')
        return df
    except FileNotFoundError:
        return None

@st.cache_data
def load_prijimacky_data():
    """Načte data z přijímacích zkoušek (CJ a MAT)."""
    try:
        df_cj = pd.read_parquet("Komplet_Prijimacky_CJ_2020_2025.parquet")
        df_mat = pd.read_parquet("Komplet_Prijimacky_MAT_2020_2025.parquet")
        
        # Přidáme identifikátor předmětu, pokud tam není
        if 'predmet' not in df_cj.columns:
            df_cj['predmet'] = 'Český jazyk'
        if 'predmet' not in df_mat.columns:
            df_mat['predmet'] = 'Matematika'
        
        # Spojíme data
        df = pd.concat([df_cj, df_mat], ignore_index=True)
        return df
    except FileNotFoundError as e:
        st.error(f"Soubor nebyl nalezen: {e}")
        return None

@st.cache_data
def process_filtered_data(df, selected_years):
    """Zpracuje data PŘIHLÁŠEK po vyfiltrování roků."""
    if df is None:
        return None, None, None

    if selected_years:
        df = df[df['rok'].isin(selected_years)].copy()
    else:
        return None, None, None

    # Převod datových typů pro skóre
    num_cols = ['c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor']
    for col in num_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.replace(',', '.', regex=False)
            df[col] = df[col].replace({'None': None, 'nan': None, '': None})
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Převod 'prijat' na čísla
    for i in range(1, 6):
        col = f'ss{i}_prijat'
        if col in df.columns:
            df[col] = df[col].astype(str).replace({'True': '1', 'False': '0', '1': '1', '2': '0', 'None': '0', 'nan': '0'})
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)

    # --- AGREGACE ŠKOL ---
    schools_list = []
    
    for i in range(1, 6):
        prefix = f'ss{i}'
        
        redizo_col = f'{prefix}_redizo'
        izo_col = f'{prefix}_izo'
        
        nazev_col = f'{prefix}_Plný název'
        if nazev_col not in df.columns: nazev_col = f'{prefix}_nazev_skoly'
        
        kraj_col = f'{prefix}_Území'
        if kraj_col not in df.columns: kraj_col = f'{prefix}_kraj'
        
        misto_col = f'{prefix}_Místo' 
        if misto_col not in df.columns: misto_col = f'{prefix}_misto'
        
        prijat_col = f'{prefix}_prijat'

        if nazev_col not in df.columns:
            continue
            
        valid = df[df[nazev_col].notna()].copy()
        
        if valid.empty:
            continue

        if redizo_col not in valid.columns: valid[redizo_col] = None
        if izo_col not in valid.columns: valid[izo_col] = None
        
        valid['unique_id'] = valid[redizo_col].fillna(valid[izo_col])
        valid['unique_id'] = valid['unique_id'].fillna(valid[nazev_col])
        valid['unique_id'] = valid['unique_id'].astype(str)

        valid[nazev_col] = valid[nazev_col].astype(str).str.strip()
        if kraj_col in valid.columns: valid[kraj_col] = valid[kraj_col].astype(str)
        if misto_col in valid.columns: valid[misto_col] = valid[misto_col].astype(str)
        
        agg_dict = {
            'c_m_procentni_skor': 'mean',
            prijat_col: 'sum',
            nazev_col: 'first',
        }
        if kraj_col in valid.columns: agg_dict[kraj_col] = 'first'
        if misto_col in valid.columns: agg_dict[misto_col] = 'first'
        
        stats = valid.groupby('unique_id').agg(agg_dict).reset_index()
        
        counts = valid.groupby('unique_id').size().reset_index(name='prihlasek')
        stats = stats.merge(counts, on='unique_id')
        
        rename_map = {
            'unique_id': 'redizo',
            'c_m_procentni_skor': 'skore',
            prijat_col: 'prijato',
            nazev_col: 'nazev',
        }
        if kraj_col in valid.columns: rename_map[kraj_col] = 'kraj'
        if misto_col in valid.columns: rename_map[misto_col] = 'misto'
        
        stats = stats.rename(columns=rename_map)
        
        if 'kraj' not in stats.columns: stats['kraj'] = 'Neznámý'
        if 'misto' not in stats.columns: stats['misto'] = 'Neznámé'
        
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
        final_schools = final_schools.sort_values('skore', ascending=False).reset_index(drop=True)
    else:
        final_schools = None

    # --- AGREGACE MĚST ---
    cities_list = []
    for i in range(1, 6):
        prefix = f'ss{i}'
        misto_col = f'{prefix}_Místo'
        if misto_col not in df.columns: misto_col = f'{prefix}_misto'
        
        redizo_col = f'{prefix}_redizo'
        izo_col = f'{prefix}_izo'
        prijat_col = f'{prefix}_prijat'
        kraj_col = f'{prefix}_Území'
        
        if misto_col not in df.columns: continue

        valid = df[df[misto_col].notna()].copy()
        
        if redizo_col not in valid.columns: valid[redizo_col] = None
        if izo_col not in valid.columns: valid[izo_col] = None
        valid['temp_id'] = valid[redizo_col].fillna(valid[izo_col]).fillna('unknown')

        if not valid.empty:
            agg_dict = {
                'c_m_procentni_skor': 'mean',
                prijat_col: 'sum',
                'temp_id': 'nunique'
            }
            if kraj_col in valid.columns: agg_dict[kraj_col] = 'first'
            
            stats = valid.groupby(misto_col).agg(agg_dict).reset_index()
            counts = valid.groupby(misto_col).size().reset_index(name='prihlasek')
            stats = stats.merge(counts, on=misto_col)
            
            rename_map = {
                misto_col: 'misto',
                'c_m_procentni_skor': 'skore',
                prijat_col: 'prijato',
                'temp_id': 'pocet_skol',
                'prihlasek': 'prihlasek'
            }
            if kraj_col in valid.columns: rename_map[kraj_col] = 'kraj'
            
            stats = stats.rename(columns=rename_map)
            if 'kraj' not in stats.columns: stats['kraj'] = ''
            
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
def process_prijimacky_data(df, selected_years):
    """Zpracuje data z PŘIJÍMACÍCH ZKOUŠEK."""
    if df is None:
        return None, None, None
    
    if selected_years:
        df = df[df['rok'].isin(selected_years)].copy()
    else:
        return None, None, None
    
    # Převod skóre na čísla
    if 'dt_skor' in df.columns:
        df['dt_skor'] = pd.to_numeric(df['dt_skor'], errors='coerce')
    if 'dt_body' in df.columns:
        df['dt_body'] = pd.to_numeric(df['dt_body'], errors='coerce')
    if 'dt_uspesnost' in df.columns:
        df['dt_uspesnost'] = pd.to_numeric(df['dt_uspesnost'], errors='coerce')
    
    # --- AGREGACE ŠKOL ---
    schools_list = []
    
    for i in range(1, 6):
        prefix = f'ss{i}'
        
        redizo_col = f'{prefix}_redizo'
        nazev_col = f'{prefix}_plný název'
        if nazev_col not in df.columns:
            nazev_col = f'{prefix}_nazev'
        
        kraj_col = f'{prefix}_kraj'
        misto_col = f'{prefix}_místo'
        
        if nazev_col not in df.columns:
            continue
        
        valid = df[df[nazev_col].notna()].copy()
        
        if valid.empty:
            continue
        
        # Vytvoření unique ID
        if redizo_col not in valid.columns:
            valid[redizo_col] = None
        valid['unique_id'] = valid[redizo_col].fillna(valid[nazev_col]).astype(str)
        
        # Agregace
        agg_dict = {
            'dt_skor': 'mean',
            'dt_body': 'mean',
            nazev_col: 'first',
        }
        
        if kraj_col in valid.columns:
            agg_dict[kraj_col] = 'first'
        if misto_col in valid.columns:
            agg_dict[misto_col] = 'first'
        
        stats = valid.groupby('unique_id').agg(agg_dict).reset_index()
        counts = valid.groupby('unique_id').size().reset_index(name='pocet_testu')
        stats = stats.merge(counts, on='unique_id')
        
        # Přejmenování
        rename_map = {
            'unique_id': 'redizo',
            'dt_skor': 'skore',
            'dt_body': 'body',
            nazev_col: 'nazev',
        }
        if kraj_col in valid.columns:
            rename_map[kraj_col] = 'kraj'
        if misto_col in valid.columns:
            rename_map[misto_col] = 'misto'
        
        stats = stats.rename(columns=rename_map)
        
        if 'kraj' not in stats.columns:
            stats['kraj'] = 'Neznámý'
        if 'misto' not in stats.columns:
            stats['misto'] = 'Neznámé'
        
        schools_list.append(stats)
    
    if schools_list:
        all_schools = pd.concat(schools_list, ignore_index=True)
        
        final_schools = all_schools.groupby('redizo').agg({
            'skore': 'mean',
            'body': 'mean',
            'pocet_testu': 'sum',
            'nazev': lambda x: x.mode()[0] if len(x.mode()) > 0 else x.iloc[0],
            'kraj': 'first',
            'misto': 'first'
        }).reset_index()
        
        final_schools['skore'] = final_schools['skore'].fillna(0)
        final_schools = final_schools.sort_values('skore', ascending=False).reset_index(drop=True)
    else:
        final_schools = None
    
    # --- AGREGACE MĚST ---
    cities_list = []
    for i in range(1, 6):
        prefix = f'ss{i}'
        misto_col = f'{prefix}_místo'
        redizo_col = f'{prefix}_redizo'
        kraj_col = f'{prefix}_kraj'
        
        if misto_col not in df.columns:
            continue
        
        valid = df[df[misto_col].notna()].copy()
        
        if redizo_col not in valid.columns:
            valid[redizo_col] = None
        valid['temp_id'] = valid[redizo_col].fillna('unknown')
        
        if not valid.empty:
            agg_dict = {
                'dt_skor': 'mean',
                'dt_body': 'mean',
                'temp_id': 'nunique'
            }
            if kraj_col in valid.columns:
                agg_dict[kraj_col] = 'first'
            
            stats = valid.groupby(misto_col).agg(agg_dict).reset_index()
            counts = valid.groupby(misto_col).size().reset_index(name='pocet_testu')
            stats = stats.merge(counts, on=misto_col)
            
            rename_map = {
                misto_col: 'misto',
                'dt_skor': 'skore',
                'dt_body': 'body',
                'temp_id': 'pocet_skol'
            }
            if kraj_col in valid.columns:
                rename_map[kraj_col] = 'kraj'
            
            stats = stats.rename(columns=rename_map)
            if 'kraj' not in stats.columns:
                stats['kraj'] = ''
            
            cities_list.append(stats)
    
    if cities_list:
        all_cities = pd.concat(cities_list, ignore_index=True)
        final_cities = all_cities.groupby('misto').agg({
            'skore': 'mean',
            'body': 'mean',
            'pocet_testu': 'sum',
            'pocet_skol': 'max',
            'kraj': 'first'
        }).reset_index()
        final_cities['skore'] = final_cities['skore'].fillna(0)
        final_cities = final_cities.sort_values('skore', ascending=False).reset_index(drop=True)
    else:
        final_cities = None
    
    # Přehled
    overview = df.groupby('rok').agg({
        'dt_skor': 'mean',
        'dt_body': 'mean',
    }).reset_index()
    overview['celkem'] = df.groupby('rok').size().values
    
    # Přidáme statistiky podle předmětu
    predmet_stats = df.groupby(['rok', 'predmet']).agg({
        'dt_skor': 'mean',
        'dt_body': 'mean',
    }).reset_index()
    
    return final_schools, final_cities, (overview, predmet_stats)

@st.cache_data
def get_school_detail_data(df, school_id, selected_years):
    """Načte detailní data pro konkrétní školu - PŘIHLÁŠKY."""
    if df is None or school_id is None:
        return None
    
    if selected_years:
        df = df[df['rok'].isin(selected_years)].copy()
    
    # Převod skóre
    num_cols = ['c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor']
    for col in num_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.replace(',', '.', regex=False)
            df[col] = df[col].replace({'None': None, 'nan': None, '': None})
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Převod prijat
    for i in range(1, 6):
        col = f'ss{i}_prijat'
        if col in df.columns:
            df[col] = df[col].astype(str).replace({'True': '1', 'False': '0', '1': '1', '2': '0', 'None': '0', 'nan': '0'})
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
    
    # Collect data
    school_data = []
    for i in range(1, 6):
        prefix = f'ss{i}'
        
        redizo_col = f'{prefix}_redizo'
        izo_col = f'{prefix}_izo'
        
        mask_redizo = pd.Series(False, index=df.index)
        mask_izo = pd.Series(False, index=df.index)
        
        if redizo_col in df.columns:
            mask_redizo = df[redizo_col].astype(str).str.replace(r'\.0$', '', regex=True) == str(school_id)
        if izo_col in df.columns:
            mask_izo = df[izo_col].astype(str).str.replace(r'\.0$', '', regex=True) == str(school_id)
            
        mask = mask_redizo | mask_izo
        subset = df[mask].copy()
        
        if not subset.empty:
            subset['priorita'] = i
            
            cols_to_keep = ['rok', 'kolo', 'c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor', 'priorita']
            
            mapping = {
                'nazev_skoly': [f'{prefix}_Plný název', f'{prefix}_nazev_skoly'],
                'kraj': [f'{prefix}_Území', f'{prefix}_kraj'],
                'misto': [f'{prefix}_Místo', f'{prefix}_misto'],
                'nazev_oboru': [f'{prefix}_nazev_oboru', f'{prefix}_Název.1'],
                'kkov': [f'{prefix}_kkov'],
                'forma': [f'{prefix}_forma', f'{prefix}_Forma'],
                'delka': [f'{prefix}_Délka', f'{prefix}_delka'],
                'jazyk': [f'{prefix}_Jazyk', f'{prefix}_jazyk'],
                'cizi_jazyk': [f'{prefix}_Cizí jazyk', f'{prefix}_cizi_jazyk'],
                'kapacita_skoly': [f'{prefix}_Kapacita', f'{prefix}_kapacita_skoly'],
                'kapacita_oboru': [f'{prefix}_Kapacita oboru', f'{prefix}_kapacita_oboru'],
                'prijat': [f'{prefix}_prijat'],
                'zrizovatel_txt': [f'{prefix}_zrizovatel']
            }
            
            for app_col, candidates in mapping.items():
                found_col = None
                for cand in candidates:
                    if cand in subset.columns:
                        found_col = cand
                        break
                
                if found_col:
                    subset[app_col] = subset[found_col]
                    cols_to_keep.append(app_col)
            
            school_data.append(subset[cols_to_keep])
    
    if school_data:
        result = pd.concat(school_data, ignore_index=True)
        return result
    return None

@st.cache_data
def get_school_detail_data_prijimacky(df, school_id, selected_years):
    """Načte detailní data pro konkrétní školu - PŘIJÍMACÍ ZKOUŠKY."""
    if df is None or school_id is None:
        return None
    
    if selected_years:
        df = df[df['rok'].isin(selected_years)].copy()
    
    # Převod skóre
    if 'dt_skor' in df.columns:
        df['dt_skor'] = pd.to_numeric(df['dt_skor'], errors='coerce')
    if 'dt_body' in df.columns:
        df['dt_body'] = pd.to_numeric(df['dt_body'], errors='coerce')
    if 'dt_uspesnost' in df.columns:
        df['dt_uspesnost'] = pd.to_numeric(df['dt_uspesnost'], errors='coerce')
    
    # Collect data
    school_data = []
    for i in range(1, 6):
        prefix = f'ss{i}'
        
        redizo_col = f'{prefix}_redizo'
        
        mask = pd.Series(False, index=df.index)
        
        if redizo_col in df.columns:
            mask = df[redizo_col].astype(str).str.replace(r'\.0$', '', regex=True) == str(school_id)
            
        subset = df[mask].copy()
        
        if not subset.empty:
            subset['priorita'] = i
            
            cols_to_keep = ['rok', 'dt_skor', 'dt_body', 'dt_uspesnost', 'predmet', 'priorita']
            
            mapping = {
                'nazev_skoly': [f'{prefix}_plný název', f'{prefix}_nazev'],
                'kraj': [f'{prefix}_kraj'],
                'misto': [f'{prefix}_místo'],
                'nazev_oboru': [f'{prefix}_nazev_oboru', f'{prefix}_obor'],
                'kkov': [f'{prefix}_kkov'],
                'kapacita_oboru': [f'{prefix}_kapacita oboru'],
            }
            
            for app_col, candidates in mapping.items():
                found_col = None
                for cand in candidates:
                    if cand in subset.columns:
                        found_col = cand
                        break
                
                if found_col:
                    subset[app_col] = subset[found_col]
                    cols_to_keep.append(app_col)
            
            school_data.append(subset[cols_to_keep])
    
    if school_data:
        result = pd.concat(school_data, ignore_index=True)
        return result
    return None

@st.cache_data
def get_city_detail_data(df, city_name, selected_years, exam_type='prihlasky'):
    """Načte detailní data pro konkrétní město."""
    if df is None or city_name is None:
        return None
    
    if selected_years:
        df = df[df['rok'].isin(selected_years)].copy()
    
    if exam_type == 'prihlasky':
        # Skóre a přijetí numeric
        for col in ['c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor']:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', '.'), errors='coerce')
                
        for i in range(1, 6):
            col = f'ss{i}_prijat'
            if col in df.columns:
                df[col] = pd.to_numeric(df[col].astype(str).replace({'True':'1', 'False':'0', 'None':'0'}), errors='coerce').fillna(0)

        city_schools = []
        
        for i in range(1, 6):
            prefix = f'ss{i}'
            misto_col = f'{prefix}_Místo'
            if misto_col not in df.columns: misto_col = f'{prefix}_misto'
            
            if misto_col not in df.columns: continue
            
            city_df = df[df[misto_col] == city_name].copy()
            
            if not city_df.empty:
                redizo_col = f'{prefix}_redizo'
                izo_col = f'{prefix}_izo'
                nazev_col = f'{prefix}_Plný název'
                if nazev_col not in df.columns: nazev_col = f'{prefix}_nazev_skoly'
                prijat_col = f'{prefix}_prijat'
                
                if redizo_col not in city_df.columns: city_df[redizo_col] = None
                if izo_col not in city_df.columns: city_df[izo_col] = None
                city_df['unique_id'] = city_df[redizo_col].fillna(city_df[izo_col]).fillna('unknown').astype(str)
                
                stats = city_df.groupby('unique_id').agg({
                    'c_m_procentni_skor': 'mean',
                    prijat_col: 'sum',
                    nazev_col: 'first'
                }).reset_index()
                
                counts = city_df.groupby('unique_id').size().reset_index(name='prihlasek')
                stats = stats.merge(counts, on='unique_id')
                
                rename_map = {
                    'unique_id': 'redizo',
                    'c_m_procentni_skor': 'skore',
                    prijat_col: 'prijato',
                    nazev_col: 'nazev'
                }
                stats = stats.rename(columns=rename_map)
                city_schools.append(stats)
                
        if city_schools:
            all_schools = pd.concat(city_schools, ignore_index=True)
            final_schools = all_schools.groupby('redizo').agg({
                'skore': 'mean',
                'prijato': 'sum',
                'prihlasek': 'sum',
                'nazev': lambda x: x.mode()[0] if len(x.mode()) > 0 else x.iloc[0]
            }).reset_index()
            
            final_schools['uspesnost'] = (final_schools['prijato'] / final_schools['prihlasek'] * 100).round(1)
            final_schools = final_schools.sort_values('skore', ascending=False).reset_index(drop=True)
            return final_schools
    
    elif exam_type == 'prijimaci':
        # Pro přijímačky
        if 'dt_skor' in df.columns:
            df['dt_skor'] = pd.to_numeric(df['dt_skor'], errors='coerce')
        if 'dt_body' in df.columns:
            df['dt_body'] = pd.to_numeric(df['dt_body'], errors='coerce')
            
        city_schools = []
        
        for i in range(1, 6):
            prefix = f'ss{i}'
            misto_col = f'{prefix}_místo'
            
            if misto_col not in df.columns: continue
            
            city_df = df[df[misto_col] == city_name].copy()
            
            if not city_df.empty:
                redizo_col = f'{prefix}_redizo'
                nazev_col = f'{prefix}_plný název'
                if nazev_col not in df.columns: nazev_col = f'{prefix}_nazev'
                
                if redizo_col not in city_df.columns: city_df[redizo_col] = None
                city_df['unique_id'] = city_df[redizo_col].fillna('unknown').astype(str)
                
                stats = city_df.groupby('unique_id').agg({
                    'dt_skor': 'mean',
                    'dt_body': 'mean',
                    nazev_col: 'first'
                }).reset_index()
                
                counts = city_df.groupby('unique_id').size().reset_index(name='pocet_testu')
                stats = stats.merge(counts, on='unique_id')
                
                rename_map = {
                    'unique_id': 'redizo',
                    'dt_skor': 'skore',
                    'dt_body': 'body',
                    nazev_col: 'nazev'
                }
                stats = stats.rename(columns=rename_map)
                city_schools.append(stats)
                
        if city_schools:
            all_schools = pd.concat(city_schools, ignore_index=True)
            final_schools = all_schools.groupby('redizo').agg({
                'skore': 'mean',
                'body': 'mean',
                'pocet_testu': 'sum',
                'nazev': lambda x: x.mode()[0] if len(x.mode()) > 0 else x.iloc[0]
            }).reset_index()
            
            final_schools = final_schools.sort_values('skore', ascending=False).reset_index(drop=True)
            return final_schools
    
    return None

# --- MOCK DATA (Zůstává pro případ chyby) ---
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
        st.button("Prohlédnout školy", use_container_width=True, on_click=go_to_page, args=('data_view',), kwargs={'interest_type': 'schools'})

    with col2:
        st.markdown("""
        <div class="menu-card">
            <h2>📍</h2>
            <h3>Lokality</h3>
            <p style="color: #64748b;">Analýza výsledků podle měst a krajů.</p>
        </div>
        """, unsafe_allow_html=True)
        st.button("Prohlédnout lokality", use_container_width=True, on_click=go_to_page, args=('data_view',), kwargs={'interest_type': 'locations'})

    with col3:
        st.markdown("""
        <div class="menu-card">
            <h2>📈</h2>
            <h3>Přehled</h3>
            <p style="color: #64748b;">Celkové statistiky, vývoj v čase a trendy.</p>
        </div>
        """, unsafe_allow_html=True)
        st.button("Celkový přehled", use_container_width=True, on_click=go_to_page, args=('data_view',), kwargs={'interest_type': 'overview'})
    
    st.markdown("<br>", unsafe_allow_html=True)
    if st.session_state.exam_type != 'prihlasky':
        c1, c2 = st.columns(2)
        with c1:
             st.button("📝 Úlohy a řešení", use_container_width=True, on_click=go_to_page, args=('data_view',), kwargs={'interest_type': 'tasks'})
        with c2:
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
    predmet_stats = None
    
    if st.session_state.exam_type == 'prihlasky':
        raw_df = load_prihlasky_data()
        
        if raw_df is not None:
            schools_df, cities_df, overview_df = process_filtered_data(raw_df, selected_years)
        else:
            st.warning("Soubor 'Prihlasky_24_25_ENRICHED.parquet' nebyl nalezen. Ujistěte se, že je ve stejné složce.")
            schools_df, cities_df, overview_df = get_mock_data()
    
    elif st.session_state.exam_type == 'prijimaci':
        raw_df = load_prijimacky_data()
        
        if raw_df is not None:
            schools_df, cities_df, overview_data = process_prijimacky_data(raw_df, selected_years)
            overview_df, predmet_stats = overview_data
        else:
            st.warning("Soubory přijímacích zkoušek nebyly nalezeny.")
            schools_df, cities_df = None, None
            overview_df, predmet_stats = None, None
    
    else:
        schools_df, cities_df, overview_df = get_mock_data()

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
                    # Rozlišení mezi přihláškami a přijímačkami
                    if st.session_state.exam_type == 'prijimaci':
                        # Pro přijímačky
                        st.markdown(f"""
                        <div class="result-container">
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                                <h3 style="margin:0;">{row['nazev']}</h3>
                                <span style="background-color:#eff6ff; color:#1d4ed8; padding:4px 12px; border-radius:15px; font-weight:bold;">
                                    {row['skore']:.1f} % úspěšnost
                                </span>
                            </div>
                            <div style="display: flex; gap: 20px; color: #64748b; font-size: 0.9rem; margin-bottom: 15px;">
                                <span>📍 {row['misto']}</span>
                                <span>🗺️ {row['kraj']}</span>
                                <span>🆔 ID: {row['redizo']}</span>
                            </div>
                            <div style="display: flex; justify-content: space-between; text-align: center; margin-bottom: 15px;">
                                <div>
                                    <div style="font-weight:bold; font-size:1.1rem;">{int(row['pocet_testu'])}</div>
                                    <div style="font-size:0.8rem; color:#64748b;">Počet testů</div>
                                </div>
                                <div>
                                    <div style="font-weight:bold; font-size:1.1rem;">{row['body']:.1f}</div>
                                    <div style="font-size:0.8rem; color:#64748b;">Ø Bodů</div>
                                </div>
                            </div>
                        """, unsafe_allow_html=True)
                    else:
                        # Pro přihlášky
                        st.markdown(f"""
                        <div class="result-container">
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                                <h3 style="margin:0;">{row['nazev']}</h3>
                                <span style="background-color:#eff6ff; color:#1d4ed8; padding:4px 12px; border-radius:15px; font-weight:bold;">
                                    {row['skore']:.1f} bodů
                                </span>
                            </div>
                            <div style="display: flex; gap: 20px; color: #64748b; font-size: 0.9rem; margin-bottom: 15px;">
                                <span>📍 {row['misto']}</span>
                                <span>🗺️ {row['kraj']}</span>
                                <span>🆔 ID: {row['redizo']}</span>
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
                        key=f"detail_{row['redizo']}_{idx}",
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
                    # Karta města - rozlišení mezi typy dat
                    if st.session_state.exam_type == 'prijimaci':
                        st.markdown(f"""
                        <div class="result-container">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <div>
                                    <h3 style="margin:0;">{row['misto']}</h3>
                                    <p style="margin:0; color:#64748b; font-size:0.9rem;">{row['kraj']}</p>
                                </div>
                                <div style="text-align:right;">
                                    <h2 style="margin:0; color:#3b82f6;">{row['skore']:.1f}%</h2>
                                    <p style="margin:0; color:#64748b; font-size:0.8rem;">Úspěšnost</p>
                                </div>
                            </div>
                            <hr style="margin: 10px 0; border: 0; border-top: 1px solid #f1f5f9;">
                            <div style="display: flex; gap: 30px; margin-bottom: 15px;">
                                <span>🏫 <b>{int(row['pocet_skol'])}</b> škol</span>
                                <span>📄 <b>{int(row['pocet_testu'])}</b> testů</span>
                                <span>📊 <b>{row['body']:.1f}</b> ø bodů</span>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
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
                if st.session_state.exam_type == 'prijimaci':
                    avg_score = overview_df['dt_skor'].mean()
                    avg_body = overview_df['dt_body'].mean()
                    total_tests = overview_df['celkem'].sum()
                    
                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Průměrná úspěšnost", f"{avg_score:.1f} %")
                    c2.metric("Průměrné body", f"{avg_body:.1f}")
                    c3.metric("Celkem testů", f"{total_tests:,}")
                    c4.metric("Analyzované roky", ", ".join(map(str, sorted(selected_years))))
                else:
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
                    if st.session_state.exam_type == 'prijimaci':
                        fig1.add_trace(go.Bar(
                            x=overview_df['rok'], 
                            y=overview_df['dt_skor'],
                            name='Úspěšnost',
                            marker_color='#3b82f6'
                        ))
                        fig1.update_layout(
                            title="Průměrná úspěšnost testů",
                            xaxis_title="Rok",
                            yaxis_title="Úspěšnost (%)",
                            template="plotly_white",
                            height=350
                        )
                    else:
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
                    # Graf - počet uchazečů/testů
                    fig2 = go.Figure()
                    fig2.add_trace(go.Bar(
                        x=overview_df['rok'],
                        y=overview_df['celkem'],
                        name='Počet testů' if st.session_state.exam_type == 'prijimaci' else 'Počet uchazečů',
                        marker_color='#10b981'
                    ))
                    fig2.update_layout(
                        title="Počet testů" if st.session_state.exam_type == 'prijimaci' else "Počet uchazečů",
                        xaxis_title="Rok",
                        yaxis_title="Počet",
                        template="plotly_white",
                        height=350
                    )
                    st.plotly_chart(fig2, use_container_width=True)
                
                st.markdown('</div>', unsafe_allow_html=True)
                
                # POROVNÁNÍ ČJ vs MATEMATIKA - pro přijímačky
                if st.session_state.exam_type == 'prijimaci' and predmet_stats is not None:
                    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
                    st.subheader("📐 Porovnání: Český jazyk vs. Matematika")
                    
                    # Pivot pro snadnější práci
                    pivot_skor = predmet_stats.pivot(index='rok', columns='predmet', values='dt_skor').reset_index()
                    
                    fig3 = go.Figure()
                    if 'Český jazyk' in pivot_skor.columns:
                        fig3.add_trace(go.Scatter(
                            x=pivot_skor['rok'],
                            y=pivot_skor['Český jazyk'],
                            mode='lines+markers',
                            name='Český jazyk',
                            line=dict(color='#3b82f6', width=3),
                            marker=dict(size=10)
                        ))
                    if 'Matematika' in pivot_skor.columns:
                        fig3.add_trace(go.Scatter(
                            x=pivot_skor['rok'],
                            y=pivot_skor['Matematika'],
                            mode='lines+markers',
                            name='Matematika',
                            line=dict(color='#f59e0b', width=3),
                            marker=dict(size=10)
                        ))
                    
                    fig3.update_layout(
                        title="Vývoj průměrné úspěšnosti podle předmětu",
                        xaxis_title="Rok",
                        yaxis_title="Úspěšnost (%)",
                        template="plotly_white",
                        height=400,
                        hovermode='x unified'
                    )
                    st.plotly_chart(fig3, use_container_width=True)
                    st.markdown('</div>', unsafe_allow_html=True)
                
                # POROVNÁNÍ ČJ vs MATEMATIKA - pro přihlášky
                elif st.session_state.exam_type == 'prihlasky':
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
                        if st.session_state.exam_type == 'prijimaci':
                            st.markdown(f"""
                            <div style="background: linear-gradient(90deg, #eff6ff 0%, #ffffff 100%); padding: 10px; border-radius: 8px; margin-bottom: 8px; border-left: 4px solid #3b82f6;">
                                <div style="font-weight: bold; color: #1e293b;">#{idx+1} {row['nazev']}</div>
                                <div style="font-size: 0.85rem; color: #64748b;">
                                    📊 {row['skore']:.1f}% úspěšnost • 📍 {row['misto']} • 🎯 {row['body']:.1f} bodů
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                        else:
                            st.markdown(f"""
                            <div style="background: linear-gradient(90deg, #eff6ff 0%, #ffffff 100%); padding: 10px; border-radius: 8px; margin-bottom: 8px; border-left: 4px solid #3b82f6;">
                                <div style="font-weight: bold; color: #1e293b;">#{idx+1} {row['nazev']}</div>
                                <div style="font-size: 0.85rem; color: #64748b;">
                                    📊 {row['skore']:.1f} bodů • 📍 {row['misto']} • ✅ {row['uspesnost']:.1f}%
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                
                with col_interesting:
                    if st.session_state.exam_type == 'prihlasky':
                        st.markdown("##### 🔥 5 nejkonkurenčnějších škol")
                        st.caption("Školy s nejvyšším poměrem přihlášek na přijaté studenty")
                        
                        valid_schools = schools_df[(schools_df['prihlasek'] >= 10) & (schools_df['prijato'] > 0)].copy()
                        valid_schools['konkurence'] = valid_schools['prihlasek'] / valid_schools['prijato']
                        most_competitive = valid_schools.nlargest(5, 'konkurence')
                        
                        for idx, row in most_competitive.iterrows():
                            st.markdown(f"""
                            <div style="background: linear-gradient(90deg, #fef3c7 0%, #ffffff 100%); padding: 10px; border-radius: 8px; margin-bottom: 8px; border-left: 4px solid #f59e0b;">
                                <div style="font-weight: bold; color: #1e293b;">{row['nazev']}</div>
                                <div style="font-size: 0.85rem; color: #64748b;">
                                    🎯 {row['konkurence']:.1f}:1 (přihlášek na místo) • 📊 {row['skore']:.1f} bodů
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                    else:
                        st.markdown("##### 📚 5 škol s nejvíce testy")
                        st.caption("Školy s nejvyšším počtem psaných testů")
                        
                        most_tests = schools_df.nlargest(5, 'pocet_testu')
                        
                        for idx, row in most_tests.iterrows():
                            st.markdown(f"""
                            <div style="background: linear-gradient(90deg, #fef3c7 0%, #ffffff 100%); padding: 10px; border-radius: 8px; margin-bottom: 8px; border-left: 4px solid #f59e0b;">
                                <div style="font-weight: bold; color: #1e293b;">{row['nazev']}</div>
                                <div style="font-size: 0.85rem; color: #64748b;">
                                    📝 {int(row['pocet_testu'])} testů • 📊 {row['skore']:.1f}% úspěšnost
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                
                st.markdown('</div>', unsafe_allow_html=True)

            # DISTRIBUCE SKÓRE
            if schools_df is not None and len(schools_df) > 0:
                st.markdown('<div class="detail-section">', unsafe_allow_html=True)
                st.subheader("📊 Distribuce průměrných skóre škol")
                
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
                
                st.markdown('</div>', unsafe_allow_html=True)

def school_detail_page():
    """Detailní stránka školy s kompletními statistikami"""
    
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
    
    col_back, col_title = st.columns([1, 5])
    with col_back:
        st.button("← Zpět na seznam", on_click=go_back)
    
    # Načteme správná data podle typu zkoušky
    if st.session_state.exam_type == 'prijimaci':
        raw_df = load_prijimacky_data()
        school_detail = get_school_detail_data_prijimacky(raw_df, st.session_state.selected_school_id, selected_years)
    else:
        raw_df = load_prihlasky_data()
        school_detail = get_school_detail_data(raw_df, st.session_state.selected_school_id, selected_years)
    
    school_id = st.session_state.selected_school_id
    
    if raw_df is None or school_id is None:
        st.error("Data nejsou k dispozici")
        return
    
    if school_detail is None or school_detail.empty:
        st.error("Pro tuto školu nejsou k dispozici data")
        return
    
    # Header
    with col_title:
        school_name = school_detail['nazev_skoly'].mode()[0] if 'nazev_skoly' in school_detail.columns else f"Škola {school_id}"
        st.title(f"🏫 {school_name}")
    
    # INFO O DATECH
    years_text = ", ".join(map(str, sorted(selected_years)))
    st.info(f"📊 Zobrazená data jsou za roky: **{years_text}**.")
    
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
    info_cols[3].metric("ID (IZO/RED)", school_id)
    st.markdown('</div>', unsafe_allow_html=True)
    
    # === PRO PŘIJÍMAČKY ===
    if st.session_state.exam_type == 'prijimaci':
        st.markdown('<div class="detail-section">', unsafe_allow_html=True)
        st.subheader("📊 Statistiky přijímacích zkoušek")
        
        # Celkové statistiky
        yearly_stats = school_detail.groupby('rok').agg({
            'dt_skor': 'mean',
            'dt_body': 'mean',
        }).reset_index()
        
        yearly_counts = school_detail.groupby('rok').size().reset_index(name='pocet_testu')
        yearly_stats = yearly_stats.merge(yearly_counts, on='rok')
        
        year_cols = st.columns(len(yearly_stats) if len(yearly_stats) > 0 else 1)
        if not yearly_stats.empty:
            for idx, (_, row) in enumerate(yearly_stats.iterrows()):
                with year_cols[idx]:
                    st.markdown(f"### {int(row['rok'])}")
                    st.metric("Úspěšnost", f"{row['dt_skor']:.1f}%")
                    st.metric("Průměrné body", f"{row['dt_body']:.1f}")
                    st.metric("Počet testů", int(row['pocet_testu']))
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Statistiky podle předmětu
        if 'predmet' in school_detail.columns:
            st.markdown('<div class="detail-section">', unsafe_allow_html=True)
            st.subheader("📐 Porovnání předmětů")
            
            predmet_stats = school_detail.groupby('predmet').agg({
                'dt_skor': 'mean',
                'dt_body': 'mean',
            }).reset_index()
            
            predmet_counts = school_detail.groupby('predmet').size().reset_index(name='pocet')
            predmet_stats = predmet_stats.merge(predmet_counts, on='predmet')
            
            col1, col2 = st.columns(2)
            for idx, (_, row) in enumerate(predmet_stats.iterrows()):
                with col1 if idx == 0 else col2:
                    st.markdown(f"""
                    <div style="background-color: #f8fafc; padding: 1rem; border-radius: 8px; border: 1px solid #e2e8f0;">
                        <h4 style="margin:0;">{row['predmet']}</h4>
                        <div style="margin-top: 10px;">
                            <div>📊 Úspěšnost: <b>{row['dt_skor']:.1f}%</b></div>
                            <div>🎯 Průměrné body: <b>{row['dt_body']:.1f}</b></div>
                            <div>📝 Počet testů: <b>{int(row['pocet'])}</b></div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            
            st.markdown('</div>', unsafe_allow_html=True)
        
        # Vývoj v čase podle předmětu
        if len(yearly_stats) > 1 and 'predmet' in school_detail.columns:
            st.markdown('<div class="detail-section">', unsafe_allow_html=True)
            st.subheader("📈 Vývoj úspěšnosti v čase")
            
            predmet_yearly = school_detail.groupby(['rok', 'predmet']).agg({
                'dt_skor': 'mean'
            }).reset_index()
            
            fig = go.Figure()
            for predmet in predmet_yearly['predmet'].unique():
                data = predmet_yearly[predmet_yearly['predmet'] == predmet]
                fig.add_trace(go.Scatter(
                    x=data['rok'],
                    y=data['dt_skor'],
                    mode='lines+markers',
                    name=predmet,
                    line=dict(width=3),
                    marker=dict(size=10)
                ))
            
            fig.update_layout(
                xaxis_title="Rok",
                yaxis_title="Úspěšnost (%)",
                template="plotly_white",
                height=400
            )
            st.plotly_chart(fig, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
    
    # === PRO PŘIHLÁŠKY ===
    else:
        # STATISTIKY PO LETECH
        st.markdown('<div class="detail-section">', unsafe_allow_html=True)
        st.subheader("📊 Statistiky podle roku")

        if 'prijat' in school_detail.columns:
            school_detail['prijat'] = pd.to_numeric(school_detail['prijat'], errors='coerce').fillna(0)

        yearly_stats = school_detail.groupby('rok').agg({
            'c_m_procentni_skor': 'mean',
            'prijat': 'sum'
        }).reset_index()

        yearly_counts = school_detail.groupby('rok').size().reset_index(name='prihlasek')
        yearly_stats = yearly_stats.merge(yearly_counts, on='rok')

        yearly_stats['uspesnost'] = yearly_stats.apply(
            lambda row: (row['prijat'] / row['prihlasek'] * 100) if row['prihlasek'] > 0 else 0, 
            axis=1
        ).round(1)

        year_cols = st.columns(len(yearly_stats) if len(yearly_stats) > 0 else 1)
        if not yearly_stats.empty:
            for idx, (_, row) in enumerate(yearly_stats.iterrows()):
                with year_cols[idx]:
                    st.markdown(f"### {int(row['rok'])}")
                    st.metric("Průměrné skóre", f"{row['c_m_procentni_skor']:.1f}")
                    st.metric("Přihlášek", int(row['prihlasek']))
                    st.metric("Přijato", int(row['prijat']))
                    st.metric("Úspěšnost", f"{row['uspesnost']:.1f}%")
        else:
            st.write("Žádná data pro statistiku po letech.")

            st.markdown('</div>', unsafe_allow_html=True)
        
        # OBORY
        if 'nazev_oboru' in school_detail.columns:
            st.markdown('<div class="detail-section">', unsafe_allow_html=True)
            st.subheader("📚 Nabízené obory a porovnání let")
            
            obory_counts = school_detail['nazev_oboru'].value_counts().reset_index()
            obory_counts.columns = ['Obor', 'Počet']
            
            for _, row_obor in obory_counts.iterrows():
                nazev_oboru = row_obor['Obor']
                obor_data = school_detail[school_detail['nazev_oboru'] == nazev_oboru].copy()
                
                st.markdown(f"#### 🎓 {nazev_oboru}")
                
                # Statická data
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
                        kap = pd.to_numeric(obor_data['kapacita_oboru'], errors='coerce').max()
                        st.caption(f"👥 Kapacita: {int(kap) if pd.notna(kap) else '-'}")

                # Výpočet po letech pro obor
                if 'prijat' in obor_data.columns:
                    obor_data['prijat'] = pd.to_numeric(obor_data['prijat'], errors='coerce').fillna(0)
                
                obor_yearly = obor_data.groupby('rok').agg({
                    'c_m_procentni_skor': 'mean',
                    'prijat': 'sum'
                }).reset_index()
                
                counts = obor_data.groupby('rok').size().reset_index(name='prihlasek')
                obor_yearly = obor_yearly.merge(counts, on='rok')
                obor_yearly['uspesnost'] = (obor_yearly['prijat'] / obor_yearly['prihlasek'] * 100).round(1)
                obor_yearly = obor_yearly.sort_values('rok')

                st.markdown("###### 📅 Porovnání ročníků:")
                if not obor_yearly.empty:
                    cols = st.columns(len(obor_yearly))
                    for idx, (_, row_year) in enumerate(obor_yearly.iterrows()):
                        with cols[idx]:
                            st.markdown(f"""
                            <div style="background-color: #f8fafc; padding: 10px; border-radius: 8px; border: 1px solid #e2e8f0; text-align: center;">
                                <div style="font-weight: bold; color: #3b82f6; margin-bottom: 5px;">Rok {int(row_year['rok'])}</div>
                                <div style="font-size: 0.9rem;">📝 Přihlášek: <b>{int(row_year['prihlasek'])}</b></div>
                                <div style="font-size: 0.9rem;">✅ Přijato: <b>{int(row_year['prijat'])}</b></div>
                                <div style="font-size: 0.9rem; margin-top: 5px; color: {'green' if row_year['uspesnost'] > 20 else '#d97706'};">
                                    📊 Úspěšnost: <b>{row_year['uspesnost']:.1f} %</b>
                                </div>
                                <div style="font-size: 0.8rem; color: #64748b; margin-top: 5px;">
                                    Ø Skóre: {row_year['c_m_procentni_skor']:.1f} b
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                st.markdown("---")
                st.markdown('</div>', unsafe_allow_html=True)

        # KAPACITY
        if 'kapacita_skoly' in school_detail.columns or 'kapacita_oboru' in school_detail.columns:
            st.markdown('<div class="detail-section">', unsafe_allow_html=True)
            st.subheader("👥 Kapacity a přijatí")
            
            cap_cols = st.columns(3)
            if 'kapacita_skoly' in school_detail.columns:
                kapacity = pd.to_numeric(school_detail['kapacita_skoly'], errors='coerce').dropna()
                if not kapacity.empty:
                    cap_cols[0].metric("Celková kapacita školy", int(kapacity.max()))
            
            if 'kapacita_oboru' in school_detail.columns:
                cols_dedup = ['nazev_oboru', 'kkov', 'kapacita_oboru']
                cols_dedup = [c for c in cols_dedup if c in school_detail.columns]
                unique_obory = school_detail[cols_dedup].drop_duplicates()
                suma_kapacit = pd.to_numeric(unique_obory['kapacita_oboru'], errors='coerce').sum()
                if suma_kapacit > 0:
                    cap_cols[1].metric("Součet kapacit oborů", int(suma_kapacit))

            if 'prijat' in school_detail.columns:
                pocet_prijatych = school_detail['prijat'].sum()
                cap_cols[2].metric("Počet přijatých (z dat)", int(pocet_prijatych))
            
            st.markdown('</div>', unsafe_allow_html=True)

        # TREND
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
            fig_trend.update_layout(xaxis_title="Rok", yaxis_title="Skóre", template="plotly_white", height=400)
            st.plotly_chart(fig_trend, use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)


def city_detail_page():
    """Detailní stránka města"""
    with st.sidebar:
        st.header("⚙️ Filtry")
        available_years = [2025, 2024]
        selected_years = st.multiselect(
            "📅 Vyberte rok(y):",
            available_years,
            default=[2025, 2024],
            key="city_detail_year_filter"
        )
        st.info("💡 Výběr roku automaticky přepočítá statistiky.")
        if st.button("🧹 Vymazat cache"):
            st.cache_data.clear()
            st.rerun()
    
    col_back, col_title = st.columns([1, 5])
    with col_back:
        st.button("← Zpět na seznam", on_click=go_back)
    
    # Load data podle typu
    if st.session_state.exam_type == 'prihlasky':
        raw_df = load_prihlasky_data()
    elif st.session_state.exam_type == 'prijimaci':
        raw_df = load_prijimacky_data()
    else:
        raw_df = None
    
    city_name = st.session_state.selected_city
    
    if raw_df is None or city_name is None:
        st.error("Data nejsou k dispozici")
        return
    
    city_schools = get_city_detail_data(raw_df, city_name, selected_years, st.session_state.exam_type)
    
    if city_schools is None or city_schools.empty:
        st.error("Pro toto město nejsou k dispozici data")
        return
    
    with col_title:
        st.title(f"📍 {city_name}")
    
    years_text = ", ".join(map(str, sorted(selected_years)))
    st.info(f"📊 Zobrazená data jsou za roky: **{years_text}**.")
    
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("📊 Přehled města")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Počet škol", len(city_schools))
    
    if st.session_state.exam_type == 'prijimaci':
        col2.metric("Celkem testů", int(city_schools['pocet_testu'].sum()))
        avg_body = city_schools['body'].mean()
        col3.metric("Průměrné body", f"{avg_body:.1f}")
        avg_score = city_schools['skore'].mean()
        col4.metric("Průměrná úspěšnost", f"{avg_score:.1f}%")
    else:
        col2.metric("Celkem přihlášek", int(city_schools['prihlasek'].sum()))
        col3.metric("Celkem přijato", int(city_schools['prijato'].sum()))
        avg_success = (city_schools['prijato'].sum() / city_schools['prihlasek'].sum() * 100).round(1)
        col4.metric("Průměrná úspěšnost", f"{avg_success}%")
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # TOP ŠKOLY
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("🏆 TOP 5 škol podle průměrného skóre")
    top_5_score = city_schools.head(5)
    
    for idx, row in top_5_score.iterrows():
        col1, col2 = st.columns([3, 1])
        with col1:
            if st.session_state.exam_type == 'prijimaci':
                st.markdown(f"""
                <div style="background-color: #f8fafc; padding: 1rem; border-radius: 8px; border: 1px solid #e2e8f0; margin-bottom: 0.5rem;">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <div>
                            <h4 style="margin:0; color:#1e293b;">#{idx+1} {row['nazev']}</h4>
                            <div style="color:#64748b; font-size:0.9rem; margin-top:5px;">
                                📝 {int(row['pocet_testu'])} testů • 📊 {row['body']:.1f} bodů průměr
                            </div>
                        </div>
                        <div style="text-align:right;">
                            <div style="font-size:1.5rem; font-weight:bold; color:#3b82f6;">{row['skore']:.1f}%</div>
                            <div style="font-size:0.8rem; color:#64748b;">úspěšnost</div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            else:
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
                            <div style="font-size:0.8rem; color:#64748b;">bodů</div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        with col2:
            st.button("🔍 Detail", key=f"city_school_det_{row['redizo']}_{idx}", use_container_width=True, on_click=go_to_page, args=('school_detail',), kwargs={'school_id': row['redizo']})
    st.markdown('</div>', unsafe_allow_html=True)
    
    # GRAF
    st.markdown('<div class="detail-section">', unsafe_allow_html=True)
    st.subheader("📈 Porovnání všech škol ve městě")
    
    if st.session_state.exam_type == 'prijimaci':
        fig = px.scatter(
            city_schools, x='pocet_testu', y='skore', size='body', hover_data=['nazev'],
            title="Vztah mezi počtem testů a úspěšností (velikost = průměrné body)",
            labels={'pocet_testu': 'Počet testů', 'skore': 'Úspěšnost (%)'}
        )
    else:
        fig = px.scatter(
            city_schools, x='prihlasek', y='skore', size='prijato', hover_data=['nazev', 'uspesnost'],
            title="Vztah mezi počtem přihlášek a skóre (velikost = počet přijatých)",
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