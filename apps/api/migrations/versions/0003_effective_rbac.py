"""Effective scoped RBAC; preserve existing grants.

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

BASE = {"status:read", "organization:read"}
MATRIX = {
    "Administrator": BASE | {"users:manage", "roles:manage", "alerts:read", "cases:read", "settings:manage",
                             "users:read", "services:read", "roles:read", "settings:read"},
    "Security Manager": BASE | {"alerts:read", "cases:read", "settings:manage", "settings:read"},
    "SOC Analyst": BASE | {"alerts:read", "cases:read"},
    "Operator": BASE | {"alerts:read", "cases:read"},
    "Approver": BASE | {"alerts:read", "cases:read"},
    "Auditor": BASE | {"audit:read"},
    "Executive Viewer": BASE | {"aggregates:read"},
}
NEW = {"users:read", "services:read", "roles:read", "settings:read"}


def upgrade():
    db = op.get_bind()
    invalid = db.execute(sa.text(
        "SELECT role FROM memberships WHERE role IS NOT NULL AND role NOT IN "
        "('Administrator','Security Manager','SOC Analyst','Operator','Approver','Auditor','Executive Viewer') LIMIT 1"
    )).first()
    if invalid:
        raise RuntimeError("unknown membership role; explicit operator review required")
    initialized = db.execute(sa.text("SELECT name FROM identity_roles LIMIT 1")).first() is not None
    for role in MATRIX:
        db.execute(sa.text("INSERT INTO identity_roles(name) VALUES (:name) ON CONFLICT DO NOTHING"), {"name": role})
    for permission in set().union(*MATRIX.values(), {"alerts:ingest"}):
        db.execute(sa.text("INSERT INTO identity_permissions(name) VALUES (:name) ON CONFLICT DO NOTHING"),
                   {"name": permission})
    for role, permissions in MATRIX.items():
        for permission in permissions if not initialized else permissions & NEW:
            db.execute(sa.text("INSERT INTO identity_role_grants(role,permission) VALUES (:role,:permission) "
                               "ON CONFLICT DO NOTHING"), {"role": role, "permission": permission})
    op.alter_column("memberships", "role", existing_type=sa.String(40), nullable=True)
    op.create_foreign_key("fk_membership_role", "memberships", "identity_roles", ["role"], ["name"])
    op.add_column("audit_log", sa.Column("details", sa.JSON(), nullable=False, server_default="{}"))


def downgrade():
    if op.get_bind().execute(sa.text("SELECT 1 FROM memberships WHERE role IS NULL LIMIT 1")).first():
        raise RuntimeError("cannot restore non-null roles without losing revocation state")
    op.drop_column("audit_log", "details")
    op.drop_constraint("fk_membership_role", "memberships", type_="foreignkey")
    op.alter_column("memberships", "role", existing_type=sa.String(40), nullable=False)
    # Keep catalog rows and operator choices; downgrading never reassigns privileges.
