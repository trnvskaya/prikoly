import logging
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import pandas as pd
import json
import os
from typing import Optional, List, Dict, Any

# ==========================================
# LOGGING CONFIGURATION
# ==========================================
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(CURRENT_DIR), "data")


# ==========================================
# API CONFIGURATION
# ==========================================
app = FastAPI(title="Education Data API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# DATA LOADING (100% IN-MEMORY)
# ==========================================
logging.info("Loading data files into memory...")

# Global variables for JSON data (initialized empty as a fallback)
priority_data_in_memory = {}
tasks_data_in_memory = []

try:
    # 1. Load Parquet files
    df_applications = pd.read_parquet(os.path.join(DATA_DIR, "jpz_prihlasky_agregovana.parquet"))
    df_results = pd.read_parquet(os.path.join(DATA_DIR, "jpz_vysledky_agregovana.parquet"))
    df_graduation = pd.read_parquet(os.path.join(DATA_DIR, "maturita_agregovana_20_25.parquet"))
    df_graduation_detailed = pd.read_parquet(os.path.join(DATA_DIR, "maturita_polozkova_20_25.parquet"))
    
    # 2. Load JSON files into RAM
    priority_file = os.path.join(DATA_DIR, 'skoly_priority.json')
    if os.path.exists(priority_file):
        with open(priority_file, 'r', encoding='utf-8') as f:
            priority_data_in_memory = json.load(f)
            
    tasks_file = os.path.join(DATA_DIR, 'ulohy_uspesnost.json')
    if os.path.exists(tasks_file):
        with open(tasks_file, 'r', encoding='utf-8') as f:
            tasks_data_in_memory = json.load(f)
            
    logging.info("Data successfully loaded! Server is running in-memory.")
except Exception as e:
    logging.error(f"Error loading datasets: {e}")


@app.get("/api/statistiky", response_model=Dict[str, str])
def get_dashboard_stats():
    """
    Dynamically calculates the total volume of analyzed item-level graduation records.
    Returns a formatted number string (e.g., '577 000') for the main dashboard display.
    """
    total_count = len(df_graduation_detailed)
    # Format the number for better readability (adds spaces as thousands separators)
    formatted_number = f"{total_count:,}".replace(",", " ")
    
    return {
        "testy": formatted_number
    }


# ==========================================
# ENDPOINTS: BASIC EXAMPLES
# ==========================================
@app.get("/api/skoly/ukazka_graf", response_model=List[Dict[str, Any]])
def get_sample_chart():
    """Returns a small sample of schools for testing purposes."""
    sample_data = df_applications[['NAZEV SKOLY', 'KAPACITA', 'PRIHLASKY CELKEM']].dropna().head(5)
    return sample_data.to_dict(orient="records")


@app.get("/api/skoly/filtr", response_model=List[Dict[str, Any]])
def filter_schools(selected_region: str = Query("Hlavní město Praha", alias="kraj_vyber")):
    """Filters schools based on the selected region."""
    df_filtered = df_applications[df_applications['KRAJ'] == selected_region]
    result = df_filtered[['NAZEV SKOLY', 'KAPACITA', 'PRIHLASKY CELKEM']].dropna().head(10)
    return result.to_dict(orient="records")


# ==========================================
# ENDPOINTS: SCHOOL PROFILES & METADATA
# ==========================================
@app.get("/api/seznam_kraju", response_model=List[str])
def get_regions_list():
    """Returns an alphabetically sorted list of all unique regions."""
    regions = df_applications['KRAJ'].dropna().unique().tolist()
    return sorted(regions)


@app.get("/api/seznam_skol/{target_region}", response_model=List[Dict[str, Any]])
def get_schools_by_region(target_region: str):
    """Returns a list of unique schools for a specific region, handling historical name changes and addresses."""
    df_region = df_applications[df_applications['KRAJ'] == target_region]
    
    # 1. If the YEAR column exists, sort data so the newest year is on top
    if 'ROK' in df_region.columns:
        df_region = df_region.sort_values(by=['REDIZO', 'ROK'], ascending=[True, False])
        
    # Definujeme sloupce, které chceme do frontendu poslat (pokud v datasetu existují)
    desired_cols = ['REDIZO', 'NAZEV SKOLY', 'OBEC', 'MISTO', 'ULICE']
    available_cols = [col for col in desired_cols if col in df_region.columns]
        
    # 2. Remove duplicates strictly by REDIZO (keeping the first, i.e., newest record)
    schools = df_region[available_cols].drop_duplicates(subset=['REDIZO'], keep='first')
    
    # 3. Sort alphabetically for the frontend dropdown menu
    schools = schools.sort_values('NAZEV SKOLY')
    
    # 4. Nahradíme případné NaN (prázdné hodnoty) za prázdný string, 
    # aby nedošlo k chybě při převodu do JSONu
    schools = schools.fillna("")
    
    return schools.to_dict(orient="records")


@app.get("/api/skola/detail/{target_redizo}", response_model=Dict[str, Any])
def get_school_profile(target_redizo: str):
    """
    Fetches comprehensive data for a specific school using its REDIZO code.
    Combines application interest, admission results, graduation success rates,
    and priority data from DiPSy.
    """
    # 1. Applications data (Interest and capacity)
    interest = df_applications[df_applications['REDIZO'] == target_redizo]
    
    # 2. Admissions data (Points required)
    admissions = df_results[df_results['REDIZO'] == target_redizo]
    
    # 3. Graduation data (Success rate)
    graduation = df_graduation[df_graduation['redizo'] == target_redizo]

    # 4. Priority data from DiPSy (Loaded directly from RAM)
    priority_data = priority_data_in_memory.get(target_redizo, [])

    # Package into a single dictionary. Using .fillna("") to prevent JSON serialization errors.
    return {
        "zajem": interest.fillna("").to_dict(orient="records"),
        "prijimacky": admissions.fillna("").to_dict(orient="records"),
        "maturity": graduation.fillna("").to_dict(orient="records"),
        "priority_dipsy": priority_data
    }

# ==========================================
# ENDPOINTS: TASKS ANALYSIS (JSON DATA)
# ==========================================

@app.get("/api/ulohy/analyza", response_model=List[Dict[str, Any]])
async def get_tasks_analysis(
    exam: str = Query("JPZ", alias="zkouska"), 
    subject: str = Query("MA", alias="predmet"), 
    year: Optional[int] = Query(None, alias="rok"),
    study_length: Optional[str] = Query(None, alias="delka_studia"),
    term: Optional[str] = Query(None, alias="termin") 
):
    """
    Analyzes and filters the difficulty level of individual test tasks.
    Operates on pre-processed item-level data of applicants and graduates.
    Uses aliases to maintain Czech RESTful URL parameters for the frontend.
    """
    if not tasks_data_in_memory:
        return [{"error": "Source data for tasks analysis is missing in memory."}]
        
    # Use data pre-loaded in RAM
    filtered_tasks = [d for d in tasks_data_in_memory if d.get("zkouska") == exam and d.get("predmet") == subject]
    
    # Filter by Year
    if year:
        filtered_tasks = [d for d in filtered_tasks if d.get("rok") == year]
        
    # Filter by Study Length (Applies only to high school admissions - JPZ)
    if study_length and study_length != "" and exam == "JPZ":
        filtered_tasks = [d for d in filtered_tasks if str(d.get("delka_studia")) == str(study_length)]
        
    # Smart filter for Terms (Resolves CERMAT's inconsistent naming conventions)
    if term and term != "":
        if term == "1":
            # Matches: 1, A, jarní (spring), řádný (regular)
            search_keywords = ["1", "a", "jarní", "radny", "řádný", "j"]
        else:
            # Matches: 2, B, podzimní (autumn), náhradní (substitute)
            search_keywords = ["2", "b", "podzimní", "nahradni", "náhradní", "p"]
            
        filtered_tasks = [
            d for d in filtered_tasks 
            if any(word in str(d.get("termin", "")).lower() for word in search_keywords)
        ]
        
    # Sort by success rate ascending (Hardest tasks first)
    filtered_tasks.sort(key=lambda x: x.get("uspesnost", 0))
    
    return filtered_tasks


# ==========================================
# ENDPOINTS: GRADUATION TRENDS
# ==========================================
@app.get("/api/maturita/trend", response_model=List[Dict[str, Any]])
async def get_graduation_trend():
    """
    Calculates the national weighted average of graduation scores 
    for Czech Language and Mathematics over the years.
    """
    try:
        # Work with a copy of the DataFrame loaded in RAM
        df_grad = df_graduation.copy()
        
        # 1. DATA CLEANING: Ensure string percentages are converted to valid floats
        numeric_columns = [
            'cesky_jazyk_prumerny_pct_skor', 'matematika_prumerny_pct_skor',
            'cesky_jazyk_konali', 'matematika_konali'
        ]
        
        for col in numeric_columns:
            if df_grad[col].dtype == object:
                df_grad[col] = df_grad[col].astype(str).str.replace(',', '.', regex=False).str.replace('%', '', regex=False)
            df_grad[col] = pd.to_numeric(df_grad[col], errors='coerce')
            
        # Filter for Spring (jarní) term
        df_spring = df_grad[df_grad['termin'].astype(str).str.contains('1|jarní|radny|jaro', case=False, na=False)]
        if df_spring.empty:
            df_spring = df_grad

        # 2. CALCULATE WEIGHTED AVERAGES
        trend_data = []
        
        for year, group in df_spring.groupby('rok'):
            # Czech Language
            cz_valid = group.dropna(subset=['cesky_jazyk_prumerny_pct_skor', 'cesky_jazyk_konali'])
            if cz_valid['cesky_jazyk_konali'].sum() > 0:
                cz_avg = (cz_valid['cesky_jazyk_prumerny_pct_skor'] * cz_valid['cesky_jazyk_konali']).sum() / cz_valid['cesky_jazyk_konali'].sum()
            else:
                cz_avg = None
                
            # Mathematics
            math_valid = group.dropna(subset=['matematika_prumerny_pct_skor', 'matematika_konali'])
            if math_valid['matematika_konali'].sum() > 0:
                math_avg = (math_valid['matematika_prumerny_pct_skor'] * math_valid['matematika_konali']).sum() / math_valid['matematika_konali'].sum()
            else:
                math_avg = None
                
            trend_data.append({
                'rok': int(year),
                'cj_prumer': cz_avg,
                'ma_prumer': math_avg
            })

        # Create final dataframe and sort by year
        trend_df = pd.DataFrame(trend_data).dropna().sort_values('rok')
        
        return trend_df.round(1).to_dict(orient='records')
        
    except Exception as e:
        logging.error(f"Error in graduation trend endpoint: {e}")
        return []

# ==========================================
# FRONTEND MOUNTING & ROUTING
# ==========================================
frontend_dir = os.path.join(os.path.dirname(CURRENT_DIR), "frontend")
app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

@app.get("/")
def serve_index():
    return FileResponse(os.path.join(frontend_dir, "index.html"))

@app.get("/{page}.html")
def serve_pages(page: str):
    file_path = os.path.join(frontend_dir, f"{page}.html")
    if os.path.exists(file_path):
        return FileResponse(file_path)
    return {"error": "Stránka nenalezena"}