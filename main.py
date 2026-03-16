from fastapi import FastAPI, APIRouter, Query
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import json
from typing import Optional, List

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


@app.get("/api/ulohy/analyza")
async def get_analyza_uloh(
    zkouska: str = Query("JPZ"), 
    predmet: str = Query("MA"), 
    rok: Optional[int] = Query(None),
    delka_studia: Optional[str] = Query(None),
    termin: Optional[str] = Query(None) # Nově je volitelný
):
    try:
        with open('data/ulohy_uspesnost.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        # 1. Základní filtry
        filtered = [d for d in data if d["zkouska"] == zkouska and d["predmet"] == predmet]
        
        if rok:
            filtered = [d for d in filtered if d["rok"] == rok]
            
        # 2. Filtr pro délku studia (pouze pokud nebyla vybrána možnost "Všechny")
        if delka_studia and delka_studia != "" and zkouska == "JPZ":
            filtered = [d for d in filtered if str(d["delka_studia"]) == str(delka_studia)]
            
        # 3. Super-chytrý filtr pro termíny (řeší zmatky Cermatu)
        if termin and termin != "":
            if termin == "1":
                # Hledá 1, A, jarní, řádný
                hledana_slova = ["1", "a", "jarní", "radny", "řádný"]
            else:
                # Hledá 2, B, podzimní, náhradní
                hledana_slova = ["2", "b", "podzimní", "nahradni", "náhradní"]
                
            filtered = [d for d in filtered if any(slovo in str(d["termin"]).lower() for slovo in hledana_slova)]
            
        filtered.sort(key=lambda x: x["uspesnost"])
        
        return filtered
        
    except FileNotFoundError:
        return {"error": "Soubor ulohy_uspesnost.json nebyl nalezen."}



import pandas as pd
import numpy as np
from fastapi import APIRouter

@app.get("/api/maturita/trend")
async def get_maturita_trend():
    try:
        # Načteme agregovaná data
        df = pd.read_parquet('data/maturita_agregovana_20_25.parquet')
        
        # 1. ČIŠTĚNÍ DAT: Potřebujeme jak % skóre, tak i počty žáků, kteří to psali
        sloupce_na_cisla = [
            'cesky_jazyk_prumerny_pct_skor', 'matematika_prumerny_pct_skor',
            'cesky_jazyk_konali', 'matematika_konali'
        ]
        
        for col in sloupce_na_cisla:
            # Převedeme na string, nahradíme čárky, vymažeme % a uděláme z toho čísla
            if df[col].dtype == object:
                df[col] = df[col].astype(str).str.replace(',', '.', regex=False).str.replace('%', '', regex=False)
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
        # Filtr na termín (jarní)
        df_jarni = df[df['termin'].astype(str).str.contains('1|jarní|radny|jaro', case=False, na=False)]
        if df_jarni.empty:
            df_jarni = df

        # 2. VÝPOČET VÁŽENÉHO PRŮMĚRU (SPRÁVNÁ METODA)
        trend_data = []
        
        for rok, group in df_jarni.groupby('rok'):
            # Český jazyk
            cj_valid = group.dropna(subset=['cesky_jazyk_prumerny_pct_skor', 'cesky_jazyk_konali'])
            if cj_valid['cesky_jazyk_konali'].sum() > 0:
                cj_prumer = (cj_valid['cesky_jazyk_prumerny_pct_skor'] * cj_valid['cesky_jazyk_konali']).sum() / cj_valid['cesky_jazyk_konali'].sum()
            else:
                cj_prumer = None
                
            # Matematika
            ma_valid = group.dropna(subset=['matematika_prumerny_pct_skor', 'matematika_konali'])
            if ma_valid['matematika_konali'].sum() > 0:
                ma_prumer = (ma_valid['matematika_prumerny_pct_skor'] * ma_valid['matematika_konali']).sum() / ma_valid['matematika_konali'].sum()
            else:
                ma_prumer = None
                
            trend_data.append({
                'rok': int(rok),
                'cj_prumer': cj_prumer,
                'ma_prumer': ma_prumer
            })

        # Vytvoříme finální tabulku a seřadíme podle roku
        trend_df = pd.DataFrame(trend_data).dropna().sort_values('rok')
        
        return trend_df.round(1).to_dict(orient='records')
        
    except Exception as e:
        print(f"Chyba v maturitním endpointu: {e}")
        return []


# # Tady doplň REDIZO školy, kterou máš teď na obrazovce (např. '600005542')
# hledane_redizo = '600006000' 

# # Vyfiltrujeme jen tuto školu a rok 2024
# test_skola = df_prihlasky[(df_prihlasky['REDIZO'] == hledane_redizo) & (df_prihlasky['ROK'] == 2024)]

# # Vypíšeme si všechny důležité sloupce, abychom našli rozdíl
# sloupce_k_porovnani = ['OBOR', 'ZAMERENI OBORU', 'FORMA VZDELAVANI', 'DELKA STUDIA', 'KAPACITA', 'PRIHLASKY CELKEM']

# print(test_skola[sloupce_k_porovnani])