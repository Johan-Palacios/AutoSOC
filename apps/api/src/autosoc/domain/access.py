"""Permission checks shared by API and application services."""

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID


class Role(StrEnum):
    ADMINISTRATOR = "Administrator"
    SECURITY_MANAGER = "Security Manager"
    SOC_ANALYST = "SOC Analyst"
    OPERATOR = "Operator"
    APPROVER = "Approver"
    AUDITOR = "Auditor"
    EXECUTIVE_VIEWER = "Executive Viewer"


ROLE_PERMISSIONS: dict[Role, frozenset[str]] = {
    Role.ADMINISTRATOR: frozenset(
        {
            "status:read",
            "organization:read",
            "users:manage",
            "roles:manage",
            "alerts:read",
            "cases:read",
            "settings:manage",
            "users:read",
            "services:read",
            "roles:read",
            "settings:read",
        }
    ),
    Role.SECURITY_MANAGER: frozenset(
        {
            "status:read",
            "organization:read",
            "alerts:read",
            "cases:read",
            "settings:manage",
            "settings:read",
        }
    ),
    Role.SOC_ANALYST: frozenset(
        {"status:read", "organization:read", "alerts:read", "cases:read"}
    ),
    Role.OPERATOR: frozenset(
        {"status:read", "organization:read", "alerts:read", "cases:read"}
    ),
    Role.APPROVER: frozenset(
        {"status:read", "organization:read", "alerts:read", "cases:read"}
    ),
    Role.AUDITOR: frozenset({"status:read", "organization:read", "audit:read"}),
    Role.EXECUTIVE_VIEWER: frozenset(
        {"status:read", "organization:read", "aggregates:read"}
    ),
}


@dataclass(frozen=True)
class Principal:
    id: UUID
    organization_id: UUID
    active: bool
    role: Role | None = None
    service_permissions: frozenset[str] = frozenset()


def permitted(principal: Principal, permission: str, organization_id: UUID) -> bool:
    if not principal.active or principal.organization_id != organization_id:
        return False
    if principal.role is not None:
        return permission in ROLE_PERMISSIONS[principal.role]
    return permission in principal.service_permissions
