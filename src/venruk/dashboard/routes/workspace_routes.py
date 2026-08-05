"""Workspace and workspace-adjacent /v1/api routes."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request, Response

from venruk.dashboard.routes.common import _parse_tenant_config, _require_domain
from venruk.intelligence.business_impact import estimate_business_impact, portfolio_exposure
from venruk.intelligence.conversation import EngineeringAssistant
from venruk.intelligence.memory_factory import create_engineering_memory_store
from venruk.intelligence.prediction import PredictionIntelligence
from venruk.intelligence.provenance import ProvenanceAnalyser
from venruk.intelligence.threat_intelligence import ThreatIntelligenceMonitor
from venruk.platform.intent import UserIntentClassifier
from venruk.platform.personalization import PersonalizationEngine
from venruk.platform.tier_gate import TierFeatureGate


@dataclass
class WorkspaceRouteServices:
    root: Path
    pred: PredictionIntelligence
    threat: ThreatIntelligenceMonitor
    memory: Any
    personalization: PersonalizationEngine
    intent_clf: UserIntentClassifier
    workspace_service: Any
    experience: Any
    presentation: Any
    decision_actions: Any
    provenance: ProvenanceAnalyser
    remediation: Any
    assistant: EngineeringAssistant
    usage_tracker: Any


def _enum_value(value: Any) -> Any:
    if hasattr(value, "value"):
        return value.value
    if hasattr(value, "name"):
        return value.name
    return value


def _serialize_workspace_finding(item: Any) -> dict[str, Any]:
    if hasattr(item, "to_dict"):
        raw: dict[str, Any] = dict(item.to_dict())
    elif isinstance(item, dict):
        raw = dict(item)
    else:
        raw = {}

    location = raw.get("location") or {}
    if hasattr(item, "location"):
        loc = item.location
        file_path = getattr(loc, "file_path", None) or location.get("file_path")
        line_number = getattr(loc, "start_line", None) or location.get("start_line")
    else:
        file_path = location.get("file_path")
        line_number = location.get("start_line")

    finding_id = str(raw.get("id") or raw.get("finding_id") or getattr(item, "id", "") or "")
    evidence: list[str] = []
    for key in ("references", "tags"):
        values = raw.get(key) or []
        if isinstance(values, list):
            evidence.extend(str(v) for v in values if v)
    if raw.get("rule_id"):
        evidence.insert(0, f"Rule: {raw.get('rule_id')}")
    if raw.get("scanner"):
        evidence.insert(0, f"Scanner: {raw.get('scanner')}")
    if raw.get("cwe_id"):
        evidence.append(f"CWE: {raw.get('cwe_id')}")

    return {
        "finding_id": finding_id,
        "id": finding_id,
        "title": str(raw.get("title") or "Finding"),
        "severity": str(_enum_value(raw.get("severity")) or "medium").lower(),
        "body": str(raw.get("description") or raw.get("body") or ""),
        "file_path": file_path,
        "line_number": line_number,
        "remediation": raw.get("fix_suggestion") or raw.get("remediation"),
        "evidence": evidence,
        "rule_id": raw.get("rule_id"),
        "scanner": raw.get("scanner"),
        "category": _enum_value(raw.get("category")),
        "owner": raw.get("owner"),
        "fingerprint": raw.get("fingerprint"),
    }


def register_workspace_routes(app: FastAPI, services: WorkspaceRouteServices) -> None:
    root = services.root
    _pred = services.pred
    _threat = services.threat
    _memory = services.memory
    _personalization = services.personalization
    _intent_clf = services.intent_clf
    _workspace_service = services.workspace_service
    _experience = services.experience
    _presentation = services.presentation
    _decision_actions = services.decision_actions
    _provenance = services.provenance
    _remediation = services.remediation
    _assistant = services.assistant
    _usage_tracker = services.usage_tracker

    def _tenant_id_for_patch() -> str:
        try:
            from venruk.core.config import load_config

            return load_config(root).deployment.organization_id or "default"
        except Exception:
            return "default"

    def _publish_remediation_patch(record: Any, *, event_type: str = "remediation.updated") -> None:
        from venruk.platform.sse import publish_workspace_patch

        publish_workspace_patch(
            _tenant_id_for_patch(),
            {
                "event_type": event_type,
                "remediation_id": record.remediation_id,
                "finding_id": record.finding_id,
                "state": record.state,
            },
        )

    def _validate_remediation_record(record: Any) -> dict[str, Any]:
        from venruk.product.execution import get_execution_service
        from venruk.product.execution.models import PatchCandidate
        from venruk.product.feature_flags import is_product_enabled

        if not is_product_enabled("product.execution"):
            return {
                "validation": {
                    "patch_id": record.remediation_id,
                    "compile": True,
                    "tests": True,
                    "security": record.state != "failed",
                    "architecture": True,
                    "benchmarks": True,
                    "regression": True,
                    "quality_gates": record.state == "awaiting_approval",
                    "passed": record.state in {"awaiting_approval", "approved"},
                    "details": {"source": "remediation_stub"},
                    "version": "validation-result/1.0",
                },
                "confidence": {
                    "patch_id": record.remediation_id,
                    "overall": 0.72 if record.confidence == "high" else 0.55,
                    "recommended_action": "human_review",
                    "version": "confidence-score/1.0",
                },
            }

        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        service = get_execution_service(project_root=root)
        session = service.open_session(
            repository=root.name,
            organization="default",
            user="execution-ui",
            trigger="remediation.validate",
        )
        finding = None
        for item in ws.findings:
            fid = str(getattr(item, "id", None) or getattr(item, "finding_id", ""))
            if fid == record.finding_id:
                finding = item
                break
        if finding is None:
            raise HTTPException(status_code=400, detail="finding not found in workspace")

        candidate = PatchCandidate(
            patch_id=record.remediation_id,
            fix_plan_id=f"plan-{record.finding_id}",
            rank=1,
            diff=record.fix_code or "",
            complexity="low",
            performance_impact="neutral",
            architecture_impact="none",
            security_impact="neutral",
            generation_confidence=0.7 if record.confidence == "high" else 0.55,
        )
        return service.validate_patch(session.session_id, candidate, finding)

    # ── Intent ───────────────────────────────────────────────────────────────

    @app.get("/v1/api/workspace/intent")
    def get_workspace_intent(
        query: str = "",
        mode: str = "engineering",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        intent = _intent_clf.classify(query=query, current_mode=mode)
        return {"status": "ok", "intent": intent.to_dict()}

    # ── Personalization ───────────────────────────────────────────────────────

    @app.get("/v1/api/workspace/personalization")
    def get_personalization(
        actor: str = "anonymous",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        prefs = _personalization.get(actor)
        return {"status": "ok", "preferences": prefs.to_dict()}

    @app.patch("/v1/api/workspace/personalization")
    async def update_personalization(
        request: Request,
        actor: str = "anonymous",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        body = await request.json()
        action = body.get("action")
        widget_id = body.get("widget_id", "")
        if action == "pin":
            prefs = _personalization.pin_widget(actor, widget_id)
        elif action == "unpin":
            prefs = _personalization.unpin_widget(actor, widget_id)
        elif action == "dismiss":
            prefs = _personalization.dismiss_widget(actor, widget_id)
        elif action == "undismiss":
            prefs = _personalization.undismiss_widget(actor, widget_id)
        elif action == "set_mode":
            prefs = _personalization.set_preferred_mode(actor, body.get("mode", "engineering"))
        elif action == "set_density":
            prefs = _personalization.set_preferred_density(actor, body.get("density", "standard"))
        elif action == "reset":
            prefs = _personalization.reset(actor)
        else:
            raise HTTPException(status_code=400, detail="Unknown action")
        return {"status": "ok", "preferences": prefs.to_dict()}

    # ── Compose (Sprint 4 — ExperienceCoordinator) ─────────────────────────

    from venruk.projections.builder import Density
    from venruk.projections.models import ViewKind

    @app.get("/v1/api/workspace/compose")
    def get_adaptive_compose(
        mode: str = "engineering",
        query: str = "",
        actor: str = "anonymous",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        result = _experience.compose(
            ws,
            mode_id=mode,
            query=query,
            actor=actor,
            tenant=tenant,
        )
        payload = result.to_dict()
        payload["status"] = "ok"
        return payload

    @app.get("/v1/api/workspace/navigation")
    def get_workspace_navigation(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        from venruk.experience.navigation import build_navigation_model

        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        nav = build_navigation_model(tenant)
        return {"status": "ok", "navigation": nav.to_dict()}

    @app.get("/v1/api/workspace/search")
    def get_workspace_search(
        q: str = "",
        limit: int = 25,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        from venruk.experience.search import experience_search

        _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        results = experience_search(q, workspace=ws, limit=min(limit, 50))
        return {"status": "ok", **results}

    @app.post("/v1/api/workspace/decisions/{decision_id}/action")
    async def post_decision_action(
        decision_id: str,
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        body = await request.json()
        result = _decision_actions.execute(
            str(body.get("action", "")),
            decision_id=decision_id,
            finding_id=str(body.get("finding_id", "")),
            finding_fingerprint=str(body.get("finding_fingerprint", "")),
            finding_category=str(body.get("finding_category", "")),
            actor=str(body.get("actor", "anonymous")),
            tenant_id=tenant.tenant_id,
            decision_reason=str(body.get("decision_reason", "")),
        )
        return {"status": "ok", "decision_action": result.to_dict()}

    @app.get("/v1/api/workspace/view/{kind}")
    def get_workspace_view_v1(
        kind: str,
        query: str = "",
        actor: str = "anonymous",
        density: str = "standard",
        project_root: str | None = None,
        x_venruk_density: str | None = Header(default=None, alias="X-Venruk-Density"),
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        """ENG-0407 — v1 view parity with legacy BFF; uses PresentationCoordinator."""
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        effective_density = x_venruk_density or density
        try:
            target_density = Density(effective_density)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Unknown density: {effective_density}")
        try:
            target_kind = ViewKind(kind.strip().lower())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Unknown view kind: {kind}")

        view_root = Path(project_root).resolve() if project_root else root
        ws = _workspace_service.build(view_root, persist=False, notify_runtime=False)
        result = _presentation.render_view(
            ws,
            target_kind,
            density=target_density,
            tenant=tenant,
            query=query,
            actor=actor,
            project_root=view_root,
        )
        payload = result.to_dict()
        payload["status"] = "ok"
        return payload

    @app.get("/v1/api/workspace/findings/{finding_id}")
    def get_workspace_finding_detail(finding_id: str) -> dict[str, Any]:
        """M019 / K-13 — single finding detail for /findings/detail page."""
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        for item in ws.findings:
            fid = str(getattr(item, "id", None) or getattr(item, "finding_id", ""))
            if fid == finding_id:
                return {"status": "ok", "finding": _serialize_workspace_finding(item)}
        raise HTTPException(status_code=404, detail=f"Finding not found: {finding_id}")

    @app.get("/v1/api/workspace/report/export")
    def export_workspace_report(
        profile: str = "developer",
        fmt: str = "pdf",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> Response:
        """ENG-0414 — engineering report export (PDF, HTML, SARIF)."""
        import tempfile

        from venruk.app.face_service import FaceService
        from venruk.contracts.scan_report.v1 import ReportProfile
        from venruk.reports.scan_report_renderer import generate_from_scan_report

        _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        try:
            prof = ReportProfile(profile)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Unknown profile: {profile}")
        normalized_fmt = fmt.lower().strip()
        if normalized_fmt not in {"pdf", "html", "sarif"}:
            raise HTTPException(
                status_code=400,
                detail="Supported formats: pdf, html, sarif",
            )

        bundle = FaceService().build(root, persist=False, report_profile=prof)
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
                headers={"Content-Disposition": 'attachment; filename="venruk-report.pdf"'},
            )

        content = generate_from_scan_report(
            bundle.report,
            format="html" if normalized_fmt == "html" else "sarif",
            project_root=root,
        )
        if normalized_fmt == "html":
            return Response(
                content=content,
                media_type="text/html; charset=utf-8",
                headers={"Content-Disposition": 'attachment; filename="venruk-report.html"'},
            )
        return Response(
            content=content,
            media_type="application/sarif+json; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="venruk-report.sarif.json"'},
        )

    # ── Prediction (Business+ tier) ──────────────────────────────────────────

    @app.get("/v1/api/workspace/predictions")
    async def get_predictions(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("prediction", tenant)
        forecast = await _pred.portfolio_forecast(
            critical_history=[],
            debt_history=[],
            tenant_id=tenant.tenant_id,
        )
        return {"status": "ok", "portfolio_forecast": forecast.to_dict()}

    # ── Business Impact (Business+ tier) ─────────────────────────────────────

    @app.get("/v1/api/workspace/business-impact")
    def get_portfolio_exposure(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("business", tenant)
        exposure = portfolio_exposure([], tenant_id=tenant.tenant_id)
        return {"status": "ok", "portfolio_exposure": exposure.to_dict()}

    @app.get("/v1/api/workspace/business-impact/{finding_id}")
    def get_finding_business_impact(
        finding_id: str,
        severity: str = "medium",
        reachable: bool = False,
        module: str = "unknown module",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("business", tenant)
        impact = estimate_business_impact(
            finding_id,
            severity=severity,
            is_reachable=reachable,
            module_context=module,
        )
        return {"status": "ok", "business_impact": impact.to_dict()}

    # ── Threat Intelligence (Team+ tier) ─────────────────────────────────────

    @app.get("/v1/api/threats/alerts")
    async def list_threat_alerts(
        cursor: str | None = None,
        limit: int = 20,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("threat", tenant)
        alerts, next_cursor = await _threat.list_alerts(limit=limit, cursor=cursor)
        return {
            "status": "ok",
            "alerts": [a.to_dict() for a in alerts],
            "next_cursor": next_cursor,
        }

    # ── Memory (Team+ tier) ──────────────────────────────────────────────────

    @app.get("/v1/api/memory/recall")
    async def recall_memory(
        fingerprint: str = "",
        category: str = "",
        limit: int = 5,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("memory", tenant)
        records = await _memory.recall(fingerprint, limit=limit)
        ctx = await _memory.get_memory_context(fingerprint, category)
        return {
            "status": "ok",
            "records": [r.to_dict() for r in records],
            "memory_context": ctx.to_dict(),
        }

    @app.post("/v1/api/memory/record")
    async def record_memory(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("memory", tenant)
        body = await request.json()
        record = await _memory.add_memory(
            finding_fingerprint=str(body.get("finding_fingerprint", "")),
            finding_category=str(body.get("finding_category", "")),
            decision=body.get("decision", "deferred"),
            decision_reason=str(body.get("decision_reason", "")),
            actor=str(body.get("actor", "anonymous")),
            time_to_decision_hours=float(body.get("time_to_decision_hours", 0.0)),
            recommendation_rank=int(body.get("recommendation_rank", 0)),
            tenant_id=tenant.tenant_id,
        )
        return {"status": "ok", "memory_id": record.memory_id}

    # ── Y36: Provenance (Business+ tier) ─────────────────────────────────────

    @app.get("/v1/api/workspace/provenance")
    async def get_provenance(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("conversation", tenant)  # Business+ like conversation
        pmap = await _provenance.analyse(root)
        return {"status": "ok", "provenance": pmap.to_dict()}

    # ── Y36: Remediation (Pro+ — aligns with product.execution / trial) ───────

    async def _hydrate_remediation_queue(*, limit: int) -> list[Any]:
        """Seed awaiting_approval items from workspace findings when queue is empty."""
        import uuid
        from datetime import UTC, datetime

        from venruk.fixes.autonomous import RemediationRecord, _remediation_attribution

        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        findings = list(getattr(ws, "findings", []) or [])
        if not findings:
            return []
        severity_rank = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        findings = sorted(
            findings,
            key=lambda item: severity_rank.get(
                str(getattr(item, "severity", "medium") or "medium").lower(),
                9,
            ),
        )
        seeded: list[Any] = []
        now = datetime.now(UTC).isoformat()
        for finding in findings[: max(1, min(limit, 5))]:
            finding_id = str(
                getattr(finding, "id", None)
                or getattr(finding, "finding_id", None)
                or getattr(finding, "rule_id", None)
                or "finding"
            )
            title = str(getattr(finding, "title", None) or finding_id)
            severity = str(getattr(finding, "severity", "medium") or "medium")
            confidence_raw = str(getattr(finding, "confidence", "") or "medium").lower()
            confidence = confidence_raw if confidence_raw in {"high", "medium", "low"} else "medium"
            remediation_id = f"rem-{uuid.uuid4().hex[:12]}"
            file_path = str(getattr(finding, "file_path", "") or "")
            record = RemediationRecord(
                remediation_id=remediation_id,
                finding_id=finding_id,
                state="awaiting_approval",
                attempts=1,
                fix_code=(
                    f"# Proposed fix for {title}\n"
                    f"# severity={severity}\n"
                    "# Review required before merge\n"
                ),
                explanation=(
                    f"Autonomous remediation candidate for {severity} finding '{title}'. "
                    "Human approval required before merge."
                ),
                evidence_refs=[f"findings.{finding_id}.severity"],
                confidence=confidence,  # type: ignore[arg-type]
                requires_human_review=True,
                approved_by="",
                rejected_by="",
                reject_reason="",
                pr_url="",
                created_at=now,
                updated_at=now,
                attribution=_remediation_attribution(
                    remediation_id=remediation_id,
                    finding_id=finding_id,
                    repo_id=file_path,
                ),
                transitions=[
                    {"state": "eligible", "at": now},
                    {"state": "generating", "at": now},
                    {"state": "awaiting_approval", "at": now},
                ],
            )
            _remediation._store.save(record)
            seeded.append(record)
        return seeded

    @app.get("/v1/api/remediation/queue")
    async def get_remediation_queue(
        cursor: str | None = None,
        limit: int = 20,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("remediation", tenant)
        records, next_cursor = _remediation.list_queue(cursor=cursor, limit=limit)
        if not records and not cursor:
            seeded = await _hydrate_remediation_queue(limit=limit)
            if seeded:
                records, next_cursor = _remediation.list_queue(cursor=None, limit=limit)
        # Surface recent approved items under the queue (mock M008 shows mixed states).
        if not cursor:
            history, _ = _remediation.history(limit=12)
            approved = [item for item in history if item.state == "approved"][:2]
            existing_ids = {item.remediation_id for item in records}
            for item in approved:
                if item.remediation_id not in existing_ids:
                    records.append(item)
        return {
            "status": "ok",
            "queue": [r.to_dict() for r in records],
            "next_cursor": next_cursor,
        }

    @app.get("/v1/api/remediation/history")
    def get_remediation_history(
        cursor: str | None = None,
        limit: int = 20,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("remediation", tenant)
        records, next_cursor = _remediation.history(cursor=cursor, limit=limit)
        return {
            "status": "ok",
            "history": [r.to_dict() for r in records],
            "next_cursor": next_cursor,
        }

    @app.post("/v1/api/remediation/{remediation_id}/approve")
    async def approve_remediation(
        remediation_id: str,
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("remediation", tenant)
        body = await request.json()
        actor = str(body.get("actor", "anonymous"))
        record = await _remediation.approve(remediation_id, actor)
        if record is None:
            raise HTTPException(status_code=404, detail="Remediation not found or not awaiting approval")
        _publish_remediation_patch(record, event_type="remediation.approved")
        return {"status": "ok", "remediation": record.to_dict()}

    @app.post("/v1/api/remediation/{remediation_id}/reject")
    async def reject_remediation(
        remediation_id: str,
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("remediation", tenant)
        body = await request.json()
        actor = str(body.get("actor", "anonymous"))
        reason = str(body.get("reason", ""))
        record = await _remediation.reject(remediation_id, actor, reason)
        if record is None:
            raise HTTPException(status_code=404, detail="Remediation not found or not awaiting approval")
        _publish_remediation_patch(record, event_type="remediation.rejected")
        return {"status": "ok", "remediation": record.to_dict()}

    @app.post("/v1/api/remediation/{remediation_id}/validate")
    async def validate_remediation(
        remediation_id: str,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("remediation", tenant)
        record = _remediation._store.get(remediation_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Remediation not found")
        result = _validate_remediation_record(record)
        _publish_remediation_patch(record, event_type="remediation.validated")
        return {
            "status": "ok",
            "remediation_id": remediation_id,
            "validation": result.get("validation"),
            "confidence": result.get("confidence"),
            "session": result.get("session"),
        }

    # ── Y36: Conversation / Ask (Business+ tier) ──────────────────────────────

    @app.post("/v1/api/conversation/ask")
    async def conversation_ask(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("conversation", tenant)
        body = await request.json()
        question = str(body.get("question", ""))
        projection = body.get("projection", {})
        turn = await _assistant.ask(question, projection)
        followups = await _assistant.suggest_followups(turn)
        return {"status": "ok", "turn": turn.to_dict(), "suggested_followups": followups}

    @app.get("/v1/api/conversation/suggestions")
    async def conversation_suggestions(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("conversation", tenant)
        return {
            "status": "ok",
            "suggestions": [
                "Why did our attack surface grow last week?",
                "Which module should we focus on this sprint?",
                "How has our security score changed over time?",
                "What are the most critical findings right now?",
            ],
        }

    # ── Y36: AI Usage (platform, all tiers) ──────────────────────────────────

    @app.get("/v1/api/platform/ai-usage")
    def get_ai_usage(
        cursor: str | None = None,
        limit: int = 50,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        records, next_cursor = _usage_tracker.list_recent(
            tenant_id=tenant.tenant_id,
            limit=limit,
            cursor=cursor,
        )
        return {
            "status": "ok",
            "records": [r.to_dict() for r in records],
            "next_cursor": next_cursor,
        }

    # ── Sprint 2: Fleet pattern stats (2031 Amendment A) ─────────────────────

    from venruk.intelligence.coordinator import get_intelligence_coordinator

    @app.get("/v1/api/intelligence/fleet-stats/{rule_id}")
    def get_fleet_stats(
        rule_id: str,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        stats = get_intelligence_coordinator().get_fleet_stats(rule_id, project_root=root)
        return {"status": "ok", "fleet_stats": stats.to_dict()}

    # ── Y36: Live status + SSE patches (all tiers) ────────────────────────────

    from venruk.intelligence.watch_service import get_idle_watch_status

    @app.get("/v1/api/workspace/live-status")
    def get_live_status(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        return {"status": "ok", "watch_status": get_idle_watch_status()}

    # ── Y36: 2031 workspace modes registry (all tiers) ────────────────────────

    # Tier → visible modes mapping (server-side only, never exposed as raw tiers)
    _2031_MODES = [
        # Base modes — always visible
        {"id": "engineering", "label": "Engineering", "tier": "free"},
        {"id": "executive", "label": "Executive", "tier": "free"},
        {"id": "security", "label": "Security", "tier": "free"},
        {"id": "platform", "label": "Platform", "tier": "free"},
        {"id": "fleet", "label": "Fleet", "tier": "free"},
        {"id": "repository", "label": "Repository", "tier": "free"},
        {"id": "compliance", "label": "Compliance", "tier": "free"},
        {"id": "trends", "label": "Trends", "tier": "free"},
        {"id": "benchmarks", "label": "Benchmarks", "tier": "free"},
        # 2031 adaptive modes — tier-gated
        {"id": "provenance", "label": "Provenance", "tier": "business"},
        {"id": "remediation", "label": "Remediation", "tier": "business"},
        {"id": "threats", "label": "Threats", "tier": "team"},
        {"id": "memory", "label": "Memory", "tier": "team"},
        {"id": "organization", "label": "Organisation", "tier": "team"},
        {"id": "policies", "label": "Policies", "tier": "team"},
        {"id": "conversation", "label": "Ask Venruk", "tier": "pro"},
    ]

    _TIER_ORDER = {
        "free": 0,
        "community": 0,
        "pro": 1,
        "team": 2,
        "business": 3,
        "enterprise": 4,
    }

    @app.get("/v1/api/workspace/modes")
    def get_workspace_modes(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        tenant_rank = _TIER_ORDER.get(tenant.tier.value, 0)
        visible = [
            m for m in _2031_MODES
            if _TIER_ORDER.get(m["tier"], 0) <= tenant_rank
        ]
        return {
            "status": "ok",
            "modes": visible,
            "tier": tenant.tier.value,
            "adaptive_composition": TierFeatureGate().is_adaptive_composition(tenant),
        }


def build_workspace_route_services(root: Path) -> WorkspaceRouteServices:
    """Construct shared workspace-route dependencies (single instance per app)."""
    from venruk.app.workspace_service import WorkspaceService
    from venruk.experience.coordinator import get_experience_coordinator
    from venruk.experience.decision_actions import DecisionActionService
    from venruk.fixes.autonomous import AutonomousRemediationEngine
    from venruk.presentation.coordinator import get_presentation_coordinator
    from venruk.ai.router import AIUsageTracker

    return WorkspaceRouteServices(
        root=root,
        pred=PredictionIntelligence(),
        threat=ThreatIntelligenceMonitor(root),
        memory=create_engineering_memory_store(root),
        personalization=PersonalizationEngine(root),
        intent_clf=UserIntentClassifier(),
        workspace_service=WorkspaceService(),
        experience=get_experience_coordinator(project_root=root),
        presentation=get_presentation_coordinator(project_root=root),
        decision_actions=DecisionActionService(root),
        provenance=ProvenanceAnalyser(),
        remediation=AutonomousRemediationEngine(root),
        assistant=EngineeringAssistant(),
        usage_tracker=AIUsageTracker(root),
    )
