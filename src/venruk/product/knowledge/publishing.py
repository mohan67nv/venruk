"""Publishing Runtime (K5) — target resolution + export orchestration."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from venruk.product.feature_flags import is_product_enabled
from venruk.product.knowledge.export import ExportPipeline, artifact_to_scan_report
from venruk.product.knowledge.models import PublicationManifest, content_hash

DEFAULT_TARGETS: tuple[str, ...] = ("markdown", "html")
EXTERNAL_TARGETS: frozenset[str] = frozenset({"slack", "teams", "wallboard"})

_TARGET_FORMAT: dict[str, str] = {
    "markdown": "markdown",
    "md": "markdown",
    "html": "html",
    "pdf": "pdf",
    "json": "json",
}

_TARGET_EXTENSION: dict[str, str] = {
    "markdown": "md",
    "html": "html",
    "pdf": "pdf",
    "json": "json",
    "slack": "json",
    "teams": "json",
    "wallboard": "json",
}


class PublishingRuntime:
    """Resolve targets and invoke ENG-0406 export pipeline (§7 step 8)."""

    def __init__(self, *, project_root: Path | str = ".") -> None:
        self._root = Path(project_root).resolve()
        self._export = ExportPipeline()
        self._artifacts_dir = self._root / ".venruk" / "knowledge" / "artifacts"

    def resolve_targets(
        self,
        requested: tuple[str, ...] | None = None,
        *,
        allow_external: bool | None = None,
    ) -> tuple[str, ...]:
        targets = requested or DEFAULT_TARGETS
        if allow_external is None:
            allow_external = is_product_enabled("product.knowledge.external_targets")
        resolved: list[str] = []
        for target in targets:
            t = target.strip().lower()
            if t in EXTERNAL_TARGETS and not allow_external:
                continue
            if t in _TARGET_FORMAT or t in EXTERNAL_TARGETS:
                resolved.append(t)
        return tuple(resolved or DEFAULT_TARGETS)

    def publish(
        self,
        *,
        artifact_kind: str,
        artifact_id: str,
        payload: dict[str, Any],
        repo_id: str,
        snapshot_id: str,
        targets: tuple[str, ...] | None = None,
        publisher: str = "system",
        scan_id: str = "",
    ) -> PublicationManifest:
        resolved = self.resolve_targets(targets)
        scan_report = artifact_to_scan_report(
            artifact_kind=artifact_kind,
            artifact_id=artifact_id,
            payload=payload,
            repo_id=repo_id,
            snapshot_id=snapshot_id,
            scan_id=scan_id,
        )

        exports: dict[str, str] = {}
        failed: list[str] = []
        formats: list[str] = []

        artifact_dir = self._artifacts_dir / artifact_kind / artifact_id
        artifact_dir.mkdir(parents=True, exist_ok=True)

        for target in resolved:
            path = self._publish_target(
                target,
                scan_report=scan_report,
                artifact_kind=artifact_kind,
                payload=payload,
                artifact_dir=artifact_dir,
            )
            if path is None:
                failed.append(target)
            else:
                rel = str(path.relative_to(self._root))
                exports[target] = rel
                formats.append(_TARGET_FORMAT.get(target, target))

        manifest = PublicationManifest.build(
            artifact_id=artifact_id,
            artifact_kind=artifact_kind,
            targets=resolved,
            formats=tuple(formats),
            content_hash=content_hash(payload),
            exports=exports,
            failed_targets=tuple(failed),
            publisher=publisher,
        )
        if not exports:
            raise RuntimeError(f"Publication aborted — all targets failed for {artifact_id}")
        return manifest

    def _publish_target(
        self,
        target: str,
        *,
        scan_report: Any,
        artifact_kind: str,
        payload: dict[str, Any],
        artifact_dir: Path,
    ) -> Path | None:
        ext = _TARGET_EXTENSION.get(target, "txt")
        out = artifact_dir / f"{target}.{ext}"

        for attempt in range(2):
            try:
                if target in _TARGET_FORMAT:
                    fmt = _TARGET_FORMAT[target]
                    self._export.export(
                        scan_report,
                        fmt,  # type: ignore[arg-type]
                        output_path=out,
                        project_root=self._root,
                    )
                    return out
                if target == "slack":
                    return self._export_external_slack(payload, artifact_kind, out)
                if target == "teams":
                    return self._export_external_teams(payload, artifact_kind, out)
                if target == "wallboard":
                    return self._export_wallboard(payload, artifact_kind, out)
            except Exception:
                if attempt == 1:
                    return None
        return None

    def _export_external_slack(
        self, payload: dict[str, Any], artifact_kind: str, out: Path
    ) -> Path:
        from venruk.presentation.renderers.slack_teams import SlackTeamsRenderer

        view = self._export.artifact_view(artifact_kind, payload)
        renderer = SlackTeamsRenderer(self._root)
        blocks = renderer.render_slack_blocks(view)
        out.write_text(json.dumps(blocks, indent=2), encoding="utf-8")
        return out

    def _export_external_teams(
        self, payload: dict[str, Any], artifact_kind: str, out: Path
    ) -> Path:
        from venruk.presentation.renderers.slack_teams import SlackTeamsRenderer

        view = self._export.artifact_view(artifact_kind, payload)
        renderer = SlackTeamsRenderer(self._root)
        card = renderer.render_teams_card(view)
        out.write_text(json.dumps(card, indent=2), encoding="utf-8")
        return out

    def _export_wallboard(
        self, payload: dict[str, Any], artifact_kind: str, out: Path
    ) -> Path:
        from venruk.presentation.renderers.wallboard import WallboardRenderer

        view = self._export.artifact_view(artifact_kind, payload)
        renderer = WallboardRenderer(self._root)
        board = renderer.render_view(view)
        out.write_text(json.dumps(board, indent=2), encoding="utf-8")
        return out
