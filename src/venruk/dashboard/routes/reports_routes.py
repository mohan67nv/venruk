"""Organization reports BFF — M013 catalog, export, and schedules."""
from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request, Response

from venruk.dashboard.routes.common import _parse_tenant_config, _require_domain

REPORT_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "id": "engineering-digest",
        "title": "Engineering digest",
        "description": "Developer-oriented scan summary with findings and recommendations.",
        "profile": "developer",
        "formats": ["pdf", "html", "sarif"],
        "audience": "engineering",
        "card_style": "paper",
    },
    {
        "id": "executive-summary",
        "title": "Executive summary",
        "description": "Leadership brief — health grade, top risks, and decision queue.",
        "profile": "executive",
        "formats": ["pdf", "html"],
        "audience": "leadership",
        "card_style": "paper",
    },
    {
        "id": "security-posture",
        "title": "Security posture",
        "description": "Security profile export for audit and compliance review.",
        "profile": "security",
        "formats": ["pdf", "html", "sarif"],
        "audience": "compliance",
        "card_style": "paper",
    },
    {
        "id": "compliance-pack",
        "title": "Compliance pack",
        "description": "SARIF + compliance profile bundle for gate integrations.",
        "profile": "compliance",
        "formats": ["sarif", "pdf"],
        "audience": "compliance",
        "card_style": "paper",
    },
)

_CATALOG_BY_ID = {item["id"]: item for item in REPORT_CATALOG}


def _schedules_path(root: Path) -> Path:
    return root / ".venruk" / "store" / "report_schedules.json"


def _load_schedules(root: Path) -> list[dict[str, Any]]:
    path = _schedules_path(root)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def _save_schedules(root: Path, schedules: list[dict[str, Any]]) -> None:
    path = _schedules_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(schedules, indent=2) + "\n", encoding="utf-8")


def register_reports_routes(app: FastAPI, root: Path) -> None:
    @app.get("/v1/api/reports/export", response_model=None)
    def reports_export(
        report_id: str | None = None,
        fmt: str = "pdf",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any] | Response:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)

        if not report_id:
            return {"status": "ok", "reports": list(REPORT_CATALOG)}

        spec = _CATALOG_BY_ID.get(report_id)
        if spec is None:
            raise HTTPException(status_code=404, detail=f"Unknown report: {report_id}")

        normalized_fmt = fmt.lower().strip()
        allowed = spec.get("formats") or []
        if normalized_fmt not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"Format {normalized_fmt} not supported for {report_id}",
            )

        import tempfile

        from venruk.app.face_service import FaceService
        from venruk.contracts.scan_report.v1 import ReportProfile
        from venruk.reports.scan_report_renderer import generate_from_scan_report

        try:
            prof = ReportProfile(str(spec["profile"]))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid profile: {spec['profile']}") from exc

        bundle = FaceService().build(root, persist=False, report_profile=prof)
        filename_base = report_id.replace("_", "-")

        if normalized_fmt == "pdf":
            with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
                generate_from_scan_report(
                    bundle.report,
                    format="pdf",
                    output_path=Path(tmp.name),
                )
                content = Path(tmp.name).read_bytes()
            return Response(
                content=content,
                media_type="application/pdf",
                headers={
                    # report_id validated against REPORT_CATALOG only — safe attachment name
                    "Content-Disposition": f'attachment; filename="{filename_base}.pdf"',  # venruk:ignore CC-HDR-004
                },
            )

        export_fmt = "html" if normalized_fmt == "html" else "sarif"
        content = generate_from_scan_report(
            bundle.report,
            format=export_fmt,
            project_root=root,
        )
        if normalized_fmt == "html":
            return Response(
                content=content,
                media_type="text/html; charset=utf-8",
                headers={
                    "Content-Disposition": f'attachment; filename="{filename_base}.html"',  # venruk:ignore CC-HDR-004
                },
            )
        return Response(
            content=content,
            media_type="application/sarif+json; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename_base}.sarif.json"',  # venruk:ignore CC-HDR-004
            },
        )

    @app.get("/v1/api/reports/schedule")
    def list_report_schedules(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        return {"status": "ok", "schedules": _load_schedules(root)}

    @app.post("/v1/api/reports/schedule")
    async def create_report_schedule(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        body = await request.json()
        report_id = str(body.get("report_id", "")).strip()
        if report_id not in _CATALOG_BY_ID:
            raise HTTPException(status_code=400, detail="report_id required and must be catalog id")
        cadence = str(body.get("cadence", "weekly")).strip()
        fmt = str(body.get("fmt", "pdf")).strip().lower()
        recipients = body.get("recipients") or []
        if not isinstance(recipients, list):
            raise HTTPException(status_code=400, detail="recipients must be a list")

        entry = {
            "schedule_id": str(uuid.uuid4()),
            "report_id": report_id,
            "report_title": _CATALOG_BY_ID[report_id]["title"],
            "cadence": cadence,
            "fmt": fmt,
            "recipients": [str(r) for r in recipients],
            "created_at": datetime.now(UTC).isoformat(),
            "enabled": True,
        }
        schedules = _load_schedules(root)
        schedules.append(entry)
        _save_schedules(root, schedules)
        return {"status": "ok", "schedule": entry}
