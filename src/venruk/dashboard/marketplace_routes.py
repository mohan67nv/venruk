"""P6-8 — marketplace dashboard API routes."""
from __future__ import annotations

from pathlib import Path

from fastapi import Depends, HTTPException

from venruk.dashboard.enterprise import require_scope, resolve_identity
from venruk.trust.identity import IdentityContext
from venruk.trust.scopes import Scope


def register_marketplace_routes(app, *, project_root: Path) -> None:
    @app.get("/api/marketplace/connectors")
    def list_marketplace_connectors(
        project_root_param: str | None = None,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_READ)),
    ) -> dict:
        del identity
        from venruk.ecosystem.marketplace_service import MarketplaceService

        root = Path(project_root_param or project_root)
        service = MarketplaceService(root)
        return {"status": "ok", "connectors": service.list_connectors()}

    @app.post("/api/marketplace/connectors/{plugin_id}/enable")
    def enable_marketplace_connector(
        plugin_id: str,
        project_root_param: str | None = None,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_ADMIN)),
    ) -> dict:
        del identity
        from venruk.ecosystem.marketplace_service import MarketplaceService

        root = Path(project_root_param or project_root)
        service = MarketplaceService(root)
        try:
            connector = service.enable_connector(plugin_id)
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(403, str(exc)) from exc
        return {"status": "ok", "connector": connector}

    @app.post("/api/marketplace/connectors/{plugin_id}/disable")
    def disable_marketplace_connector(
        plugin_id: str,
        project_root_param: str | None = None,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_ADMIN)),
    ) -> dict:
        del identity
        from venruk.ecosystem.marketplace_service import MarketplaceService

        root = Path(project_root_param or project_root)
        service = MarketplaceService(root)
        try:
            connector = service.disable_connector(plugin_id)
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        return {"status": "ok", "connector": connector}

    @app.get("/api/marketplace/revocations")
    def list_marketplace_revocations(
        project_root_param: str | None = None,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_READ)),
    ) -> dict:
        del identity
        from venruk.ecosystem.marketplace_service import MarketplaceService

        root = Path(project_root_param or project_root)
        service = MarketplaceService(root)
        return {"status": "ok", "revocations": service.list_revocations()}

    @app.post("/api/marketplace/connectors/{plugin_id}/revoke")
    def revoke_marketplace_connector(
        plugin_id: str,
        reason: str = "compromised_plugin",
        signing_key_id: str = "",
        project_root_param: str | None = None,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_ADMIN)),
    ) -> dict:
        del identity
        from venruk.ecosystem.marketplace_service import MarketplaceService

        root = Path(project_root_param or project_root)
        service = MarketplaceService(root)
        try:
            record = service.revoke_connector(
                plugin_id,
                reason=reason,
                signing_key_id=signing_key_id,
            )
        except KeyError as exc:
            raise HTTPException(404, str(exc)) from exc
        return {"status": "ok", "revocation": record}

    @app.post("/api/marketplace/signing/rotate")
    def rotate_marketplace_signing_key(
        old_key_id: str,
        new_key_id: str,
        compromised_plugins: str = "",
        project_root_param: str | None = None,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_ADMIN)),
    ) -> dict:
        del identity
        from venruk.ecosystem.marketplace_service import MarketplaceService

        root = Path(project_root_param or project_root)
        service = MarketplaceService(root)
        plugins = tuple(item.strip() for item in compromised_plugins.split(",") if item.strip())
        result = service.rotate_signing_key(
            old_key_id=old_key_id,
            new_key_id=new_key_id,
            compromised_plugins=plugins,
        )
        return {"status": "ok", "rotation": result}

    @app.get("/api/marketplace/rule-packs")
    def list_published_rule_packs(
        project_root_param: str | None = None,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_READ)),
    ) -> dict:
        del identity
        from venruk.scanners.rulepack.publish import RulePackPublisher

        root = Path(project_root_param or project_root)
        publications = RulePackPublisher(root).list_publications()
        return {
            "status": "ok",
            "rule_packs": [item.to_dict() for item in publications],
        }
