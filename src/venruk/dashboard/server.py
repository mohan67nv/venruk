"""Dashboard server — Intelligence Store + fleet + EngineeringWorkspace (Wave B)."""
import os
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session

from venruk.core.config import load_config
from venruk.dashboard.models.db import init_db, get_db, DBFinding, DBScan
from venruk.dashboard.store_sync import sync_store_to_db
from venruk.workspace import DashboardKind, create_workspace, render_dashboard_view

app = FastAPI(title="Venruk Enterprise Dashboard", version="1.3.0")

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

BASE_DIR = Path(__file__).parent
FRONTEND_DIR = BASE_DIR / "frontend"
DEFAULT_PROJECT_ROOT = Path(os.environ.get("VENRUK_PROJECT_ROOT", os.getcwd())).resolve()

FRONTEND_DIR.mkdir(parents=True, exist_ok=True)


def _project_root(project_root: str | None = None) -> Path:
    return Path(project_root or DEFAULT_PROJECT_ROOT).resolve()


def _profile_allows_fleet(project_root: Path) -> bool:
    try:
        cfg = load_config(project_root)
        return cfg.deployment.profile != "solo"
    except Exception:
        return False


@app.on_event("startup")
def startup_event() -> None:
    init_db()
    try:
        from venruk.dashboard.models.db import SessionLocal

        db = SessionLocal()
        try:
            sync_store_to_db(DEFAULT_PROJECT_ROOT, db)
        finally:
            db.close()
    except Exception:
        pass


class DashboardData(BaseModel):
    findings: list[dict]
    metrics: dict


@app.get("/api/sync-store")
def sync_store_to_dashboard(
    project_root: str | None = None,
    db: Session = Depends(get_db),
) -> dict:
    """Sync latest Intelligence Store scan into dashboard DB (preferred)."""
    return sync_store_to_db(_project_root(project_root), db)


@app.get("/api/sync")
def sync_legacy_redirect(
    project_root: str | None = None,
    db: Session = Depends(get_db),
) -> dict:
    """Legacy path — redirects to store sync (cache.json retired)."""
    return sync_store_to_dashboard(project_root=project_root, db=db)


@app.get("/api/fleet")
def fleet_health(project_root: str | None = None) -> dict:
    """Fleet health from Gen2 public API (composition only)."""
    root = _project_root(project_root)
    if not _profile_allows_fleet(root):
        return {"status": "skipped", "message": "Fleet view requires Team+ profile"}

    from venruk.fleet.persistence import default_registry_path, load_fleet_registry

    path = default_registry_path(root)
    if not path.exists():
        return {"status": "error", "message": "Fleet registry not found"}

    fabric = load_fleet_registry(path)
    summary = fabric.summary()
    stale = [
        {
            "repo_id": d.repo_id,
            "name": d.display_name or d.repo_id,
            "last_scan_at": str(d.last_scan) if d.last_scan else None,
        }
        for d in fabric.stale_repositories()
    ]
    return {
        "status": "ok",
        "summary": summary,
        "stale_repositories": stale,
        "repository_count": len(fabric.repositories()),
    }


@app.get("/api/findings")
def get_findings(db: Session = Depends(get_db)) -> dict:
    """Serve the latest scan findings from DB."""
    try:
        findings = db.query(DBFinding).all()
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
                    "start_line": f.start_line,
                },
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


@app.get("/api/workspace")
def get_workspace(project_root: str | None = None) -> dict:
    """EngineeringWorkspace snapshot — composition over intelligence pipeline."""
    root = _project_root(project_root)
    workspace = create_workspace(root, persist=False, notify_runtime=False)
    return {"status": "ok", "workspace": workspace.to_dict()}


@app.get("/api/workspace/dashboard/{kind}")
def get_workspace_dashboard(kind: str, project_root: str | None = None) -> dict:
    """Dashboard view from EngineeringWorkspace — no direct scanner calls."""
    root = _project_root(project_root)
    workspace = create_workspace(root, persist=False, notify_runtime=False)
    try:
        dash = render_dashboard_view(workspace, kind)
    except (KeyError, ValueError):
        return {"status": "error", "message": f"Unknown dashboard kind: {kind}"}
    return {"status": "ok", "dashboard": dash}


@app.get("/api/workspace/dashboards")
def list_workspace_dashboards() -> dict:
    return {"kinds": [k.value for k in DashboardKind]}


app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
