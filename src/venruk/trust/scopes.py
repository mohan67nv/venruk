"""FND3 — JWT/RBAC auth scopes for enterprise endpoints."""
from __future__ import annotations

from enum import Enum

from venruk.trust.identity import IdentityContext


class Scope(str, Enum):
    REPO_READ = "repo:read"
    REPO_WRITE = "repo:write"
    REPO_EXPORT = "repo:export"
    ORG_READ = "org:read"
    ORG_ADMIN = "org:admin"
    COMPLIANCE_READ = "compliance:read"


ROLE_SCOPES: dict[str, frozenset[Scope]] = {
    "admin": frozenset(Scope),
    "developer": frozenset(
        {
            Scope.REPO_READ,
            Scope.REPO_WRITE,
            Scope.REPO_EXPORT,
            Scope.ORG_READ,
        }
    ),
    "viewer": frozenset({Scope.REPO_READ, Scope.ORG_READ}),
    "compliance": frozenset(
        {
            Scope.REPO_READ,
            Scope.REPO_EXPORT,
            Scope.COMPLIANCE_READ,
            Scope.ORG_READ,
        }
    ),
}


def scopes_for_roles(roles: tuple[str, ...]) -> frozenset[Scope]:
    granted: set[Scope] = set()
    for role in roles:
        granted.update(ROLE_SCOPES.get(role, ()))
    return frozenset(granted)


def has_scope(identity: IdentityContext, scope: Scope) -> bool:
    return scope in scopes_for_roles(identity.roles)


def require_scopes(identity: IdentityContext, *scopes: Scope) -> None:
    missing = [scope.value for scope in scopes if not has_scope(identity, scope)]
    if missing:
        raise PermissionError(f"Missing scopes: {', '.join(missing)}")
