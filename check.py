import pandas as pd
from pathlib import Path
import re

# --- NASTAVENÍ (Musí být stejné jako při spojování) ---
ROOT_DIR = "data baka"
PARQUET_FILE = "jpz_uchazeci_sjednoceno_24_25.parquet"
TARGET_YEARS = [2024, 2025]
EXCLUDE_DIRS = ["4leta", "6leta", "8leta", "cj", "mat", "matematika", "cestina"]

print("🔍 ZAČÍNÁM KONTROLU POČTU ŘÁDKŮ...")
print("-" * 60)

# 1. Spočítáme řádky ve zdrojových Excel souborech
expected_total = 0
found_files = []

for file_path in Path(ROOT_DIR).rglob("*.xlsx"):
    # Filtry (stejné jako v hlavním skriptu)
    rok_match = re.search(r"(20\d{2})", str(file_path))
    rok = int(rok_match.group(1)) if rok_match else None
    if rok not in TARGET_YEARS: continue
    
    path_parts = [p.lower() for p in file_path.parts]
    if any(excluded in path_parts for excluded in EXCLUDE_DIRS): continue
    if file_path.name.startswith("~$"): continue

    # Načteme jen první sloupec pro rychlost (stačí nám počet řádků)
    try:
        df = pd.read_excel(file_path, engine='openpyxl', usecols=[0]) 
        count = len(df)
        expected_total += count
        found_files.append((file_path.name, count))
        print(f"📄 {file_path.name}: {count} řádků")
    except Exception as e:
        print(f"❌ Chyba čtení {file_path.name}: {e}")

print("-" * 60)

# 2. Spočítáme řádky ve výsledném Parquetu
try:
    final_df = pd.read_parquet(PARQUET_FILE)
    actual_total = len(final_df)
    print(f"📦 VÝSLEDNÝ PARQUET: {actual_total} řádků")
except Exception as e:
    print(f"❌ Nelze načíst Parquet soubor: {e}")
    actual_total = -1

print("-" * 60)

# 3. Vyhodnocení
if expected_total == actual_total:
    print(f"✅ PERFEKTNÍ! Součty sedí přesně.")
    print(f"   Zdroj ({expected_total}) == Výsledek ({actual_total})")
else:
    diff = expected_total - actual_total
    print(f"⚠️ POZOR! Nesedí to o {diff} řádků.")
    print(f"   Zdroj: {expected_total}")
    print(f"   Výsledek: {actual_total}")
    if diff > 0:
        print("   (Nějaká data se při ukládání ztratila)")
    else:
        print("   (Výsledek má víc dat než zdroje - duplicity?)")