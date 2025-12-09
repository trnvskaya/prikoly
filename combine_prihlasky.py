import pandas as pd
from pathlib import Path

# --- NASTAVENÍ ---
FILE_PRIHLASKY = "NEW DATA PARQUET/jpz_uchazeci_sjednoceno_24_25_safe.parquet" 
FILE_REJSTRIK = "SkolyAObory.xlsx"
OUTPUT_FINAL = "NEW DATA PARQUET/Prihlasky_24_25_komplet_FINAL.parquet"

def clean_id(series):
    return series.astype(str).str.replace(r'\.0$', '', regex=True).str.strip()

def normalize_kkov(series):
    """Odstraní pomlčky a lomítka z kódů oborů (79-41-K/41 -> 7941K41)"""
    s = series.astype(str).str.upper().str.strip()
    s = s.str.replace('-', '', regex=False)
    s = s.str.replace('/', '', regex=False)
    s = s.str.replace(' ', '', regex=False)
    return s

def pripravit_rejstrik():
    print("📖 Načítám a čistím rejstřík...")
    df_r = pd.read_excel(FILE_REJSTRIK, dtype=str) 
    
    # 1. PŘÍPRAVA PŘEKLADAČE (IZO -> RED_IZO) - pro opravu dat 2024
    if 'IZO' in df_r.columns and 'RED_IZO' in df_r.columns:
        lookup = df_r[['IZO', 'RED_IZO']].dropna().drop_duplicates(subset=['IZO'])
        lookup['IZO'] = clean_id(lookup['IZO'])
        lookup['RED_IZO'] = clean_id(lookup['RED_IZO'])
        izo_to_redizo_map = dict(zip(lookup['IZO'], lookup['RED_IZO']))
    else:
        izo_to_redizo_map = {}
    
    # 2. VÝBĚR A PŘEJMENOVÁNÍ SLOUPCŮ
    # Tady jsou sloupce, které jsi chtěla + RED_IZO a Zřizovatel
    rename_map = {
        'RED_IZO': 'redizo',          # NUTNÉ PRO SPOJENÍ!
        'Obor': 'kkov',               # NUTNÉ PRO SPOJENÍ!
        
        # Tvé vyžádané sloupce:
        'Území': 'kraj',
        'Plný název': 'nazev_skoly',
        'Zkrácený název': 'nazev_skoly_zkr',
        'Místo': 'misto',
        'IZO': 'izo_rejstrik',        # Přejmenováno, aby se nepletlo s IZO žáka
        'Kapacita': 'kapacita_skoly', # Celková kapacita školy
        'Název.1': 'nazev_oboru',     # Název oboru
        'Délka': 'delka',
        'Jazyk': 'jazyk',
        'Kapacita oboru': 'kapacita_oboru', # Kapacita konkrétního oboru
        'Cizí jazyk': 'cizi_jazyk',
        
        # Doporučené navíc:
        'Zřizovatel': 'zrizovatel_txt'
    }
    
    # Vybereme jen ty sloupce, které v Excelu skutečně jsou
    cols = [c for c in rename_map.keys() if c in df_r.columns]
    df_r = df_r[cols].rename(columns=rename_map)
    
    # Čištění klíčů
    if 'redizo' in df_r.columns: df_r['redizo'] = clean_id(df_r['redizo'])
    if 'kkov' in df_r.columns:   df_r['kkov'] = normalize_kkov(df_r['kkov'])

    # Deduplikace (aby se žáci nenásobili)
    before = len(df_r)
    df_r = df_r.drop_duplicates(subset=['redizo', 'kkov'])
    print(f"   📉 Rejstřík: {before} -> {len(df_r)} unikátních kombinací.")
    
    return df_r, izo_to_redizo_map

def zpracovat_a_spojit():
    if not Path(FILE_PRIHLASKY).exists():
        print(f"❌ CHYBA: Nenalezen soubor {FILE_PRIHLASKY}")
        return

    df_rejstrik, prekladac_izo = pripravit_rejstrik()
    
    print(f"📂 Načítám data uchazečů...")
    df = pd.read_parquet(FILE_PRIHLASKY)
    
    for i in range(1, 6):
        prefix = f"ss{i}"
        col_izo = f"{prefix}_izo"
        col_redizo = f"{prefix}_redizo"
        col_kkov = f"{prefix}_kkov"

        if col_kkov not in df.columns: continue
        print(f"   🔧 Zpracovávám {prefix}...")

        # A) Doplnění RED_IZO z IZO (pro rok 2024)
        if col_redizo not in df.columns: df[col_redizo] = None
        if col_izo in df.columns:
            df[col_izo] = clean_id(df[col_izo])
            maska = (df[col_redizo].isna() | (df[col_redizo] == '') | (df[col_redizo] == 'None')) & (df[col_izo].notna())
            df.loc[maska, col_redizo] = df.loc[maska, col_izo].map(prekladac_izo)

        # B) Normalizace pro merge
        df[col_kkov] = normalize_kkov(df[col_kkov])
        df[col_redizo] = clean_id(df[col_redizo])

        # C) Merge
        df = pd.merge(
            df,
            df_rejstrik,
            how='left',
            left_on=[col_redizo, col_kkov],
            right_on=['redizo', 'kkov'],
            suffixes=('', '_temp')
        )
        
        # D) Přejmenování připojených sloupců (přidání prefixu ss1_, ss2_...)
        # Dynamicky vezmeme všechny sloupce z rejstříku kromě klíčů
        cols_z_rejstriku = [c for c in df_rejstrik.columns if c not in ['redizo', 'kkov']]
        
        rename_dict = {col: f"{prefix}_{col}" for col in cols_z_rejstriku}
        df = df.rename(columns=rename_dict)
        
        # Úklid
        drop_cols = ['redizo', 'kkov', 'izo_temp', 'redizo_temp', 'kkov_temp']
        df = df.drop(columns=drop_cols, errors='ignore')

    Path(OUTPUT_FINAL).parent.mkdir(exist_ok=True, parents=True)
    df.to_parquet(OUTPUT_FINAL)
    
    print("-" * 40)
    print(f"✅ HOTOVO! {OUTPUT_FINAL}")
    print(f"   Počet řádků: {len(df)}")
    
    # Kontrola
    if 'ss1_nazev_oboru' in df.columns:
        uspesnost = df['ss1_nazev_oboru'].notna().mean() * 100
        print(f"   📊 Úspěšnost napárování (1. volba): {uspesnost:.2f} %")

if __name__ == "__main__":
    zpracovat_a_spojit()