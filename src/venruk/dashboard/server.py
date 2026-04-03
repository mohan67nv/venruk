import os
import json
from pathlib import Path
from fastapi import FastAPI, Depends, BackgroundTasks
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func

from venruk.dashboard.models.db import init_db, get_db, DBFinding, DBScan, DBScore

from venruk.dashboard.store_sync import sync_store_to_db

app = FastAPI(title="Venruk Enterprise Dashboard", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost",
        "http://localhost:8000",
        "http://127.0.0.1",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Define the paths
BASE_DIR = Path(__file__).parent
FRONTEND_DIR = BASE_DIR / "frontend"
CACHE_PATH = Path(os.getcwd()) / ".venruk" / "cache.json"

# Make sure frontend dir exists
FRONTEND_DIR.mkdir(parents=True, exist_ok=True)

@app.on_event("startup")
def startup_event():
    init_db()

class DashboardData(BaseModel):
    findings: list[dict]
    metrics: dict

@app.get("/api/sync-store")
def sync_store_to_dashboard(
    project_root: str = ".",
    db: Session = Depends(get_db),
) -> dict:
    """Sync latest Intelligence Store scan into dashboard DB (preferred)."""
    return sync_store_to_db(Path(project_root).resolve(), db)


@app.get("/api/sync")
def sync_cache_to_db(db: Session = Depends(get_db)) -> dict:
    """Legacy: sync cache.json. Prefer /api/sync-store."""
    if not CACHE_PATH.exists():
        return {"status": "error", "message": "No cache found."}
        
    try:
        with open(CACHE_PATH, "r", encoding="utf-8") as f:
            cache_data = json.load(f)
            
        # We just insert findings. For a real app, we'd manage scan_id and deduplicate.
        db.query(DBFinding).delete()
        
        findings = []
        for file_data in cache_data.get("files", {}).values():
            findings.extend(file_data.get("findings", []))
            
        for f in findings:
            loc = f.get("location", {})
            db_finding = DBFinding(
                id=f.get("id"),
                scan_id="latest",
                finding_id=f.get("id"),
                title=f.get("title"),
                description=f.get("description"),
                severity=f.get("severity"),
                category=f.get("category"),
                confidence=f.get("confidence"),
                file_path=loc.get("file_path"),
                start_line=loc.get("start_line"),
                rule_id=f.get("rule_id"),
                scanner=f.get("scanner")
            )
            db.merge(db_finding)
            
        db.commit()
        return {"status": "ok", "synced": len(findings)}
    except Exception as e:
        db.rollback()
        return {"status": "error", "message": str(e)}

@app.get("/api/findings")
def get_findings(db: Session = Depends(get_db)) -> dict:
    """Serve the latest scan findings from DB."""
    try:
        findings = db.query(DBFinding).all()
        # Format for frontend
        formatted = []
        for f in findings:
            formatted.append({
                "id": f.id,
                "title": f.title,
                "description": f.description,
                "severity": f.severity,
                "category": f.category,
                "location": {
                    "file_path": f.file_path,
                    "start_line": f.start_line
                }
            })
        return {"findings": formatted, "status": "ok"}
    except Exception as e:
        return {"findings": [], "error": str(e)}

@app.get("/api/metrics")
def get_metrics(db: Session = Depends(get_db)) -> dict:
    """Calculate summary metrics for the dashboard from DB."""
    try:
        total = db.query(DBFinding).count()
        critical = db.query(DBFinding).filter(DBFinding.severity == "CRITICAL").count()
        high = db.query(DBFinding).filter(DBFinding.severity == "HIGH").count()
        medium = db.query(DBFinding).filter(DBFinding.severity == "MEDIUM").count()
        low = db.query(DBFinding).filter(DBFinding.severity == "LOW").count()
        quality = db.query(DBFinding).filter(DBFinding.category == "QUALITY").count()
        security = db.query(DBFinding).filter(DBFinding.category == "SECURITY").count()
        
        return {
            "total": total,
            "critical": critical,
            "high": high,
            "medium": medium,
            "low": low,
            "quality": quality,
            "security": security,
        }
    except Exception:
        return {"total": 0, "critical": 0, "high": 0, "medium": 0, "low": 0}

# Mount the static frontend
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
