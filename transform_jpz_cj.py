import pandas as pd
from pathlib import Path
import re

ROOT_DIR = "data baka/cermat - prijimacky"
OUTPUT_CJL = "cermat_CJL_2020_final.parquet"
MIN_ROK = 2020

def normalizovat_nazvy_sloupcu(df):
    """
    1. Odstraní diakritiku, mezery -> podtržítka, lowercase.
    2. Sjednotí klíčové sloupce a opraví specifické chyby (ss4_adresa.1).
    """
    new_cols = []
    for c in df.columns:
        c = str(c).strip().lower()
        c = c.replace(" ", "_")
        c = c.replace("č", "c").replace("š", "s").replace("ř", "r")
        c = c.replace("ž", "z").replace("ý", "y").replace("á", "a")
        c = c.replace("í", "i").replace("é", "e").replace("ě", "e")
        c = c.replace("ů", "u").replace("ú", "u").replace("ň", "n")
        new_cols.append(c)
    
    df.columns = new_cols

    rename_map = {
        'zkouska_zkratka': 'zkouska',
        'id': 'id_ss',
        'ss4_adresa.1': 'ss5_adresa'  # Oprava specifického sloupce v 2024
    }
    df = df.rename(columns=rename_map)
    return df

def je_neplatny_sheet(sheet_name):
    """
    Vrátí True, pokud je list legenda, vysvětlivka nebo statistika.
    """
    name = str(sheet_name).lower()
    
    zakazana_slova = [
        'vysvetl', 
        'legenda', 
        'popis', 
        'readme', 
        'vzor', 
        'statist', 
        'souhrn', 
        'analyza', 
        'uspesnost'
    ]
    
    return any(x in name for x in zakazana_slova)

def vycistit_nechtene_sloupce(df):
    cols_to_drop = []
    for col in df.columns:

        if col.startswith("bo") and col[2:].isdigit(): 
            cols_to_drop.append(col)

        elif "unnamed" in col:
            cols_to_drop.append(col)
        elif "vysvetlivky" in col:
            cols_to_drop.append(col)

        elif re.search(r'\.\d+\.\d+$', col): 
            cols_to_drop.append(col)

    if cols_to_drop:
        df = df.drop(columns=cols_to_drop, errors='ignore')
        
    return df

def zpracovat_pouze_cjl():
    data_cjl = []
    root_path = Path(ROOT_DIR)
    
    if not root_path.exists():
        print(f"❌ Chyba: Složka '{ROOT_DIR}' neexistuje.")
        return

    print(f"📂 Prohledávám: {root_path}")
    print(f"📅 Filtr: Rok {MIN_ROK}+ | CJ (Čeština) | Bez vysvětlivek")

    for file_path in root_path.rglob("*.xlsx"):
        if file_path.name.startswith("~$"): continue

        try:
            predmet_folder = file_path.parent.name.lower()
            typ_folder = file_path.parent.parent.name
            rok_folder_str = file_path.parent.parent.parent.name

            if not rok_folder_str.isdigit() or int(rok_folder_str) < MIN_ROK:
                continue
            
            if "cj" not in predmet_folder:
                continue

            print(f"   -> Načítám: {rok_folder_str} | {file_path.name}")
            
            xls_dict = pd.read_excel(file_path, sheet_name=None, engine='openpyxl')

            for sheet_name, df in xls_dict.items():

                if df.empty or je_neplatny_sheet(sheet_name):
                    continue
                
                df = normalizovat_nazvy_sloupcu(df)

                if any("vysvetlivky" in c for c in df.columns):
                    continue

                df = vycistit_nechtene_sloupce(df)

                keywords = ['redizo', 'izo', 'kod', 'kkov', 'smo', 'kraj', 'nazev', 
                            'zkratka', 'typ', 'obor', 'gsp', 'id_ss', 'zkouska', 'adresa',
                            'projekt']
                
                cols_to_convert = [c for c in df.columns if any(x in c for x in keywords)]
                
                for col in cols_to_convert:
                    df[col] = df[col].astype(str)
                    df[col] = df[col].str.replace(r'\.0$', '', regex=True)
                    df[col] = df[col].replace({'nan': None, 'NaN': None, '<NA>': None, 'None': None})

                # Metadata
                df['rok'] = int(rok_folder_str)
                df['typ_gymnazia'] = str(typ_folder)
                df['termin_sheet'] = str(sheet_name)
                df['zdroj_soubor'] = str(file_path.name)
                
                data_cjl.append(df)

        except Exception as e:
            print(f"❌ CHYBA u souboru {file_path}: {e}")

    print("-" * 40)
    if data_cjl:
        df_cjl = pd.concat(data_cjl, ignore_index=True, sort=False)
        
        for col in df_cjl.columns:
            if df_cjl[col].dtype == 'object':
                df_cjl[col] = df_cjl[col].astype(str)
                df_cjl[col] = df_cjl[col].replace({'nan': None, 'NaN': None})

        try:
            df_cjl.to_parquet(OUTPUT_CJL)
            print(f"✅ HOTOVO! Uloženo do: {OUTPUT_CJL}")
            print(f"   Počet řádků: {len(df_cjl)}")
            
            b_cols = [c for c in df_cjl.columns if c.startswith('b') and c[1:].isdigit()]
            bo_cols = [c for c in df_cjl.columns if c.startswith('bo')]
            
            print(f"   Nalezené bodové sloupce (náhled): {b_cols[:5]} ...")
            if not bo_cols:
                print("   ✨ Statistiky (bo*) byly úspěšně odstraněny.")
            else:
                print(f"   ⚠️ POZOR: Zůstaly statistické sloupce: {bo_cols}")

        except Exception as e:
            print(f"❌ CHYBA při ukládání: {e}")
    else:
        print("⚠️ Žádná data pro CJL nenalezena.")

if __name__ == "__main__":
    zpracovat_pouze_cjl()