import os
import json
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="CodeCTO Enterprise Dashboard", version="1.0.0")

# Define the paths
BASE_DIR = Path(__file__).parent
FRONTEND_DIR = BASE_DIR / "frontend"
CACHE_PATH = Path(os.getcwd()) / ".codecto" / "cache.json"

# Make sure frontend dir exists
FRONTEND_DIR.mkdir(parents=True, exist_ok=True)

class DashboardData(BaseModel):
    findings: list[dict]
    metrics: dict

@app.get("/api/findings")
def get_findings() -> dict:
    """
    Serve the latest scan findings from the cache.
    """
    if not CACHE_PATH.exists():
        return {"findings": [], "error": "No scan cache found. Run `codecto scan` first."}
    
    try:
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            cache_data = json.load(f)
            
        findings = cache_data.get("findings", [])
        return {"findings": findings, "status": "ok"}
    except Exception as e:
        return {"findings": [], "error": str(e)}

@app.get("/api/metrics")
def get_metrics() -> dict:
    """
    Calculate summary metrics for the dashboard.
    """
    if not CACHE_PATH.exists():
        return {"total": 0, "critical": 0, "high": 0, "medium": 0, "low": 0}
        
    try:
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            cache_data = json.load(f)
            
        findings = cache_data.get("findings", [])
        
        metrics = {
            "total": len(findings),
            "critical": sum(1 for f in findings if f.get("severity") == "CRITICAL"),
            "high": sum(1 for f in findings if f.get("severity") == "HIGH"),
            "medium": sum(1 for f in findings if f.get("severity") == "MEDIUM"),
            "low": sum(1 for f in findings if f.get("severity") == "LOW"),
            "quality": sum(1 for f in findings if f.get("category") == "QUALITY"),
            "security": sum(1 for f in findings if f.get("category") == "SECURITY"),
        }
        return metrics
    except Exception:
        return {"total": 0, "critical": 0, "high": 0, "medium": 0, "low": 0}

# Mount the static frontend
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
