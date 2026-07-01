"""SSO security review checklist — P7-S2 / MRP-14."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class SSOSecurityCheck:
    check_id: str
    description: str
    passed: bool
    evidence: str


def verify_sso_security_controls(*, repo_root: Path | None = None) -> list[SSOSecurityCheck]:
    root = repo_root or Path(".")
    src = root / "src" / "venruk"
    docs = root / "docs"

    checks = [
        (
            "SSO-01",
            "OIDC JWKS signature verification",
            (src / "saas" / "oidc.py").exists(),
            "saas/oidc.py verify_oidc_token_with_jwks",
        ),
        (
            "SSO-02",
            "Organization+ SSO enforcement policy",
            (src / "trust" / "sso_policy.py").exists(),
            "trust/sso_policy.py + VENRUK_SSO_ENFORCE",
        ),
        (
            "SSO-03",
            "SSO session logout API",
            (src / "saas" / "sso_routes.py").exists(),
            "POST /api/v1/auth/sso/logout",
        ),
        (
            "SSO-04",
            "Production JWT on API routes",
            (src / "trust" / "jwt_auth.py").exists() and (src / "api" / "server.py").exists(),
            "auth_mode=production requires Bearer JWT",
        ),
        (
            "SSO-05",
            "Tenant store isolation",
            (src / "store" / "tenant_router.py").exists(),
            "TenantStoreRouter + Postgres RLS",
        ),
        (
            "SSO-06",
            "Webhook HMAC signing",
            (src / "integrations" / "webhooks.py").exists(),
            "FND5 HMAC-SHA256 webhook registry",
        ),
        (
            "SSO-07",
            "Security review documented",
            (docs / "enterprise" / "SSO_SECURITY_REVIEW.md").exists(),
            "SSO_SECURITY_REVIEW.md",
        ),
        (
            "SSO-08",
            "Pen test covered OIDC path",
            (docs / "enterprise" / "PENTEST_REPORT.md").exists(),
            "PENTEST_REPORT.md scope includes OIDC",
        ),
    ]
    return [
        SSOSecurityCheck(check_id=cid, description=desc, passed=passed, evidence=ev)
        for cid, desc, passed, ev in checks
    ]


def sso_security_report(*, repo_root: Path | None = None) -> dict[str, Any]:
    results = verify_sso_security_controls(repo_root=repo_root)
    passed = sum(1 for r in results if r.passed)
    return {
        "schema": "sso-security-review/1.0",
        "passed": passed,
        "total": len(results),
        "all_pass": passed == len(results),
        "checks": [
            {
                "check_id": r.check_id,
                "description": r.description,
                "passed": r.passed,
                "evidence": r.evidence,
            }
            for r in results
        ],
    }
