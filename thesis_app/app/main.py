from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse
import pandas as pd
from pathlib import Path
import json
import numpy as np

app = FastAPI()

# Paths
BASE_PATH = Path(__file__).parent.parent
PRIHLASKY_FILE = BASE_PATH / "data" / "jpz_prihlasky_polozkova.parquet"

print(f"Base path: {BASE_PATH}")
print(f"Prihlasky file: {PRIHLASKY_FILE}")
print(f"File exists: {PRIHLASKY_FILE.exists()}")

# Mount static files
app.mount("/static", StaticFiles(directory=str(BASE_PATH / "static")), name="static")

def convert_to_json_safe(obj):
    """Convert pandas/numpy objects to JSON-safe Python types"""
    if pd.isna(obj) or (isinstance(obj, float) and (np.isnan(obj) or np.isinf(obj))):
        return None
    if isinstance(obj, (np.integer, np.int64, np.int32)):
        return int(obj)
    if isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj)
    if isinstance(obj, (list, tuple)):
        return [convert_to_json_safe(x) for x in obj]
    if isinstance(obj, dict):
        return {k: convert_to_json_safe(v) for k, v in obj.items()}
    return obj

@app.get("/")
async def home():
    return FileResponse(str(BASE_PATH / "templates" / "index.html"))

@app.get("/api/prihlasky")
async def get_prihlasky():
    """Load prihlasky data"""
    try:
        df = pd.read_parquet(PRIHLASKY_FILE)
        print(f"Loaded data: {df.shape}")
        
        # Get some basic stats
        result = {
            "total_records": int(len(df)),
            "columns": df.columns.tolist()[:20],
            "shape": [int(df.shape[0]), int(df.shape[1])],
            "sample_data": []
        }
        
        # Convert sample data safely
        for idx, row in df.head(5).iterrows():
            row_dict = {}
            for col, val in row.items():
                row_dict[col] = convert_to_json_safe(val)
            result["sample_data"].append(row_dict)
        
        # Add histogram data for one numeric column if available
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        if numeric_cols:
            col = numeric_cols[0]
            values = df[col].dropna().value_counts().head(10).sort_index()
            result["histogram"] = {
                "column": col,
                "labels": [str(convert_to_json_safe(x)) for x in values.index.tolist()],
                "data": [int(convert_to_json_safe(x)) for x in values.tolist()]
            }
        
        # Use JSONResponse to ensure safe serialization
        return JSONResponse(content=result)
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={"error": str(e), "file": str(PRIHLASKY_FILE)}
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
