import streamlit as st
import pandas as pd
import os

# Robustní cesta k souboru
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Pokud spouštíte ze složky 'prikoly', cesta se upraví:
DATA_PATH = os.path.join(BASE_DIR, 'NEW DATA PARQUET', 'Prihlasky_24_25_komplet_FINAL.parquet')

@st.cache_data
def load_prihlasky_data():
    try:
        return pd.read_parquet(DATA_PATH)
    except FileNotFoundError:
        # Zkusíme ještě o úroveň výš, kdyby spuštění probíhalo z jiné složky
        try:
            alt_path = os.path.join(os.path.dirname(BASE_DIR), 'NEW DATA PARQUET', 'Prihlasky_24_25_komplet_FINAL.parquet')
            return pd.read_parquet(alt_path)
        except:
            return None

@st.cache_data
def process_filtered_data(df, selected_years):
    if df is None: return None, None, None
    if selected_years: df = df[df['rok'].isin(selected_years)].copy()
    else: return None, None, None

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

    schools_list = []
    for i in range(1, 6):
        redizo_col = f'ss{i}_redizo'
        nazev_col = f'ss{i}_nazev_skoly'
        kraj_col = f'ss{i}_kraj'
        misto_col = f'ss{i}_misto'
        prijat_col = f'ss{i}_prijat'
        if nazev_col not in df.columns: continue
        if redizo_col not in df.columns: df[redizo_col] = None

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
        final_schools = pd.concat(schools_list, ignore_index=True).groupby('redizo').agg({
            'skore': 'mean', 'prijato': 'sum', 'prihlasek': 'sum',
            'nazev': lambda x: x.mode()[0] if len(x.mode()) > 0 else x.iloc[0],
            'kraj': 'first', 'misto': 'first'
        }).reset_index()
        final_schools['uspesnost'] = (final_schools['prijato'] / final_schools['prihlasek'] * 100).round(1)
        final_schools['skore'] = final_schools['skore'].fillna(0)
        final_schools['nazev'] = final_schools['nazev'].astype(str).str.strip()
        final_schools = final_schools.sort_values('skore', ascending=False).reset_index(drop=True)
    else: final_schools = None

    cities_list = []
    for i in range(1, 6):
        misto = f'ss{i}_misto'
        redizo = f'ss{i}_redizo'
        prijat_col = f'ss{i}_prijat'
        kraj_col = f'ss{i}_kraj'
        if misto not in df.columns: continue
        valid = df[df[misto].notna()].copy()
        if not valid.empty:
            stats = valid.groupby(misto).agg({
                'c_m_procentni_skor': 'mean', prijat_col: 'sum', redizo: 'nunique', kraj_col: 'first'
            }).reset_index()
            counts = valid.groupby(misto).size().reset_index(name='prihlasek')
            stats = stats.merge(counts, on=misto)
            stats.columns = ['misto', 'skore', 'prijato', 'pocet_skol', 'kraj', 'prihlasek']
            cities_list.append(stats)

    if cities_list:
        final_cities = pd.concat(cities_list, ignore_index=True).groupby('misto').agg({
            'skore': 'mean', 'prijato': 'sum', 'prihlasek': 'sum', 'pocet_skol': 'max', 'kraj': 'first'
        }).reset_index()
        final_cities['uspesnost'] = (final_cities['prijato'] / final_cities['prihlasek'] * 100).round(1)
        final_cities['skore'] = final_cities['skore'].fillna(0)
        final_cities = final_cities.sort_values('skore', ascending=False).reset_index(drop=True)
    else: final_cities = None

    overview = df.groupby('rok').agg({'c_m_procentni_skor': 'mean', 'c_procentni_skor': 'mean', 'm_procentni_skor': 'mean'}).reset_index()
    overview['celkem'] = df.groupby('rok').size().values
    
    return final_schools, final_cities, overview

@st.cache_data
def get_school_detail_data(df, school_id, selected_years):
    if df is None or school_id is None: return None
    if selected_years: df = df[df['rok'].isin(selected_years)].copy()
    
    num_cols = ['c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor']
    for col in num_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.replace(',', '.', regex=False)
            df[col] = df[col].replace({'None': None, 'nan': None, '': None})
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    for i in range(1, 6):
        prijat_col = f'ss{i}_prijat'
        if prijat_col in df.columns:
            df[prijat_col] = df[prijat_col].astype(str).replace({'True': '1', 'False': '0', '1': '1', '2': '0', 'None': '0', 'nan': '0', '': '0'})
            df[prijat_col] = pd.to_numeric(df[prijat_col], errors='coerce').fillna(0).astype(int)
    
    school_data = []
    for i in range(1, 6):
        redizo_col = f'ss{i}_redizo'
        if redizo_col not in df.columns: continue
        mask = df[redizo_col].astype(str) == str(school_id)
        subset = df[mask].copy()
        if not subset.empty:
            subset['priorita'] = i
            cols_to_keep = ['rok', 'kolo', 'c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor', 'priorita']
            school_cols = [
                f'ss{i}_nazev_skoly', f'ss{i}_kraj', f'ss{i}_misto', f'ss{i}_nazev_oboru', f'ss{i}_kkov', f'ss{i}_forma',
                f'ss{i}_delka', f'ss{i}_jazyk', f'ss{i}_cizi_jazyk', f'ss{i}_kapacita_skoly', f'ss{i}_kapacita_oboru',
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
        if 'prijat' in result.columns: result['prijat'] = pd.to_numeric(result['prijat'], errors='coerce').fillna(0).astype(int)
        return result
    return None

@st.cache_data
def get_city_detail_data(df, city_name, selected_years):
    if df is None or city_name is None: return None
    if selected_years: df = df[df['rok'].isin(selected_years)].copy()
    
    num_cols = ['c_m_procentni_skor', 'c_procentni_skor', 'm_procentni_skor']
    for col in num_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.replace(',', '.', regex=False)
            df[col] = df[col].replace({'None': None, 'nan': None, '': None})
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    for i in range(1, 6):
        prijat_col = f'ss{i}_prijat'
        if prijat_col in df.columns:
            df[prijat_col] = df[prijat_col].astype(str).replace({'True': '1', 'False': '0', '1': '1', '2': '0', 'None': '0', 'nan': '0', '': '0'})
            df[prijat_col] = pd.to_numeric(df[prijat_col], errors='coerce').fillna(0).astype(int)
    
    city_schools = []
    for i in range(1, 6):
        misto_col = f'ss{i}_misto'
        redizo_col = f'ss{i}_redizo'
        nazev_col = f'ss{i}_nazev_skoly'
        prijat_col = f'ss{i}_prijat'
        if misto_col not in df.columns: continue
        city_df = df[df[misto_col] == city_name].copy()
        if not city_df.empty:
            school_stats = city_df.groupby(redizo_col).agg({'c_m_procentni_skor': 'mean', prijat_col: 'sum', nazev_col: 'first'}).reset_index()
            counts = city_df.groupby(redizo_col).size().reset_index(name='prihlasek')
            school_stats = school_stats.merge(counts, on=redizo_col)
            school_stats.columns = ['redizo', 'skore', 'prijato', 'nazev', 'prihlasek']
            city_schools.append(school_stats)
    
    if city_schools:
        all_schools = pd.concat(city_schools, ignore_index=True)
        final_schools = all_schools.groupby('redizo').agg({'skore': 'mean', 'prijato': 'sum', 'prihlasek': 'sum', 'nazev': lambda x: x.mode()[0] if len(x.mode()) > 0 else x.iloc[0]}).reset_index()
        final_schools['uspesnost'] = (final_schools['prijato'] / final_schools['prihlasek'] * 100).round(1)
        final_schools = final_schools.sort_values('skore', ascending=False).reset_index(drop=True)
        return final_schools
    return None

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