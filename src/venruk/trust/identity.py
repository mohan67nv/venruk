"""TF-3 Identity and RBAC."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Permission(str, Enum):
    SCAN_READ = "scan:read"
    SCAN_WRITE = "scan:write"
    FLEET_READ = "fleet:read"
    FLEET_WRITE = "fleet:write"
    POLICY_ADMIN = "policy:admin"
    AUDIT_EXPORT = "audit:export"


@dataclass(frozen=True)
class IdentityContext:
    """Authenticated principal (TF-3)."""

    subject_id: str
    tenant_id: str = "default"
    roles: tuple[str, ...] = ()
    is_service_account: bool = False


@dataclass
class RBACContext:
    """Role-based access control evaluator."""

    role_permissions: dict[str, set[Permission]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.role_permissions:
            self.role_permissions = {
                "admin": set(Permission),
                "developer": {
                    Permission.SCAN_READ,
                    Permission.SCAN_WRITE,
                    Permission.FLEET_READ,
                },
                "viewer": {Permission.SCAN_READ, Permission.FLEET_READ},
            }

    def check(self, identity: IdentityContext, permission: Permission) -> bool:
        for role in identity.roles:
            if permission in self.role_permissions.get(role, set()):
                return True
        return False
