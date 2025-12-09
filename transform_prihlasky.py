import pandas as pd
import re
from pathlib import Path

# --- NASTAVENÍ ---
ROOT_DIR = "./"
OUTPUT_FILE = "jpz_uchazeci_sjednoceno_24_25_safe.parquet"
TARGET_YEARS = [2024, 2025]
EXCLUDE_DIRS = ["4leta", "6leta", "8leta", "cj", "mat", "matematika", "cestina"]

# --- DYNAMICKÁ TVORBA MAPOVÁNÍ ---
rename_map = {
    'celkem_%': 'c_m_procentni_skor',
    'ČJL_lepší_%': 'c_procentni_skor',
    'MA_lepší_%': 'm_procentni_skor'
}

# Generování mapování
for i in range(1, 6):
    # ROK 2024: IZO mapujeme na 'ssX_izo' (nesmíchat s redizo!)
    rename_map[f'SŠ{i}_izo'] = f'ss{i}_izo'
    
    # Ostatní sloupce
    rename_map[f'SŠ{i}_zřizovatel'] = f'ss{i}_zrizovatel'
    rename_map[f'SŠ{i}_kód_oboru'] = f'ss{i}_kkov'
    rename_map[f'SŠ{i}_forma'] = f'ss{i}_forma'
    rename_map[f'SŠ{i}_zkráceno'] = f'ss{i}_zkraceno'
    rename_map[f'SŠ{i}_přijat'] = f'ss{i}_prijat'
    rename_map[f'SŠ{i}_důvod_nepřijetí'] = f'ss{i}_duvod_neprijeti'

data_list = []

print(f"🚀 Začínám bezpečné zpracování (IZO a RED_IZO odděleně)...")

for file_path in Path(ROOT_DIR).rglob("*.xlsx"):
    
    # 1. Získání roku
    rok_match = re.search(r"(20\d{2})", str(file_path))
    rok = int(rok_match.group(1)) if rok_match else None
    if rok not in TARGET_YEARS: continue

    # 2. Filtr složek
    if any(excluded in str(file_path).lower() for excluded in EXCLUDE_DIRS): continue
    if file_path.name.startswith("~$"): continue

    try:
        # DTYPE=STR je nutnost pro kódy škol
        xls = pd.read_excel(file_path, sheet_name=None, dtype=str)
        
        for sheet_name, df in xls.items():
            df.columns = df.columns.str.strip()
            cols = df.columns.tolist()
            
            # --- 2024 (Má sloupce SŠ1_izo) ---
            if 'SŠ1_izo' in cols:
                print(f"✅ 2024 (IZO): {file_path.name}")
                df = df.rename(columns=rename_map)
                valid_data = True

            # --- 2025 (Má sloupce ss1_redizo) ---
            elif 'ss1_redizo' in cols:
                print(f"✅ 2025 (RED_IZO): {file_path.name}")
                # Zde už jsou názvy správně, nemusíme přejmenovávat
                valid_data = True
                
            else:
                valid_data = False

            if valid_data:
                df['rok'] = rok
                df['zdroj_soubor'] = file_path.name
                
                # ČIŠTĚNÍ ID (odstranění .0 a mezer)
                # Projdeme všechny sloupce, co vypadají jako ID
                target_cols = [c for c in df.columns if 'izo' in c or 'kkov' in c]
                for col in target_cols:
                    df[col] = df[col].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
                    df[col] = df[col].replace({'nan': None, 'None': None, '': None})

                data_list.append(df)
                break 

    except Exception as e:
        print(f"❌ Chyba {file_path.name}: {e}")

# --- ULOŽENÍ ---
print("-" * 60)
if data_list:
    final_df = pd.concat(data_list, ignore_index=True, sort=False)
    final_df.to_parquet(OUTPUT_FILE)
    
    print(f"🎉 Hotovo! Data uložena do: {OUTPUT_FILE}")
    print(f"Celkem řádků: {len(final_df)}")
    
    # Kontrola sloupců
    has_izo = 'ss1_izo' in final_df.columns
    has_redizo = 'ss1_redizo' in final_df.columns
    
    print("\n🔍 Výsledek sjednocení:")
    print(f"   Sloupec 'ss1_izo' (pro data 2024) existuje: {has_izo}")
    print(f"   Sloupec 'ss1_redizo' (pro data 2025) existuje: {has_redizo}")
    print("   (Je správné, že existují oba. Ve druhém kroku je sloučíme přes rejstřík.)")
else:
    print("⚠️ Žádná data.")