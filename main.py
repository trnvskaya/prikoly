from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd

app = FastAPI(title="Data Školství API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. NAČTENÍ VŠECH 3 AGREGOVANÝCH SOUBORŮ
print("Načítám Parquet soubory do paměti...")
df_prihlasky = pd.read_parquet("data/jpz_prihlasky_agregovana.parquet")
df_vysledky = pd.read_parquet("data/jpz_vysledky_agregovana.parquet")
df_maturity = pd.read_parquet("data/maturita_agregovana_20_25.parquet")
print("Data úspěšně načtena! Server běží.")


# Tvůj původní endpoint pro první ukázku
@app.get("/api/skoly/ukazka_graf")
def ukazka_graf():
    ukazka = df_prihlasky[['NAZEV SKOLY', 'KAPACITA', 'PRIHLASKY CELKEM']].dropna().head(5)
    return ukazka.to_dict(orient="records")

# Tvůj původní endpoint pro filtrování krajů
@app.get("/api/skoly/filtr")
def filtruj_skoly(kraj_vyber: str = "Hlavní město Praha"):
    df_filtr = df_prihlasky[df_prihlasky['KRAJ'] == kraj_vyber]
    vysledek = df_filtr[['NAZEV SKOLY', 'KAPACITA', 'PRIHLASKY CELKEM']].dropna().head(10)
    return vysledek.to_dict(orient="records")


# ---------------------------------------------------------
# NOVÉ: Kompletní profil jedné školy (propojení 3 souborů)
# ---------------------------------------------------------
@app.get("/api/skola/detail/{hledane_redizo}")
def kompletni_profil_skoly(hledane_redizo: str):
    """
    Tento endpoint dostane REDIZO a vrátí všechna dostupná data 
    z přihlášek, výsledků přijímaček a maturit pro danou školu.
    """
    
    # 1. Data z přihlášek (Zájem a kapacita)
    zajem = df_prihlasky[df_prihlasky['REDIZO'] == hledane_redizo]
    
    # 2. Data z výsledků JPZ (Jaké byly body)
    prijimacky = df_vysledky[df_vysledky['REDIZO'] == hledane_redizo]
    
    # 3. Data z maturit (Úspěšnost) - tady máš malá písmena
    maturity = df_maturity[df_maturity['redizo'] == hledane_redizo]

    # Všechno zabalíme do jednoho slovníku a pošleme na web.
    # Používáme .fillna(""), aby prázdné buňky nedělaly chyby v JSONu.
    return {
        "zajem": zajem.fillna("").to_dict(orient="records"),
        "prijimacky": prijimacky.fillna("").to_dict(orient="records"),
        "maturity": maturity.fillna("").to_dict(orient="records")
    }

# ---------------------------------------------------------
# NOVÉ: Kaskádové filtry (Kraj -> Škola)
# ---------------------------------------------------------
@app.get("/api/seznam_kraju")
def seznam_kraju():
    """Vrátí abecedně seřazený seznam všech unikátních krajů."""
    # Vezmeme sloupec KRAJ, vyhodíme prázdné hodnoty a uděláme unikátní seznam
    kraje = df_prihlasky['KRAJ'].dropna().unique().tolist()
    return sorted(kraje)

@app.get("/api/seznam_skol/{hledany_kraj}")
def seznam_skol_kraj(hledany_kraj: str):
    """Vrátí seznam škol (REDIZO a Název) pro konkrétní kraj."""
    # Vyfiltrujeme jen daný kraj
    df_kraj = df_prihlasky[df_prihlasky['KRAJ'] == hledany_kraj]
    
    # Vezmeme REDIZO a NAZEV SKOLY, odstraníme duplikáty a seřadíme abecedně
    skoly = df_kraj[['REDIZO', 'NAZEV SKOLY']].drop_duplicates().sort_values('NAZEV SKOLY')
    
    return skoly.to_dict(orient="records")

# Tady doplň REDIZO školy, kterou máš teď na obrazovce (např. '600005542')
hledane_redizo = '600006000' 

# Vyfiltrujeme jen tuto školu a rok 2024
test_skola = df_prihlasky[(df_prihlasky['REDIZO'] == hledane_redizo) & (df_prihlasky['ROK'] == 2024)]

# Vypíšeme si všechny důležité sloupce, abychom našli rozdíl
sloupce_k_porovnani = ['OBOR', 'ZAMERENI OBORU', 'FORMA VZDELAVANI', 'DELKA STUDIA', 'KAPACITA', 'PRIHLASKY CELKEM']

print(test_skola[sloupce_k_porovnani])