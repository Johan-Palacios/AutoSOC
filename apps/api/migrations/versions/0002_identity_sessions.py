"""Local identity lifecycle and opaque BFF sessions.

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("users", "service_identities"):
        op.add_column(table, sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
        op.add_column(table, sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    # Legacy services stay denied until explicitly mapped to a verified client.
    op.add_column("service_identities", sa.Column("client_id", sa.String(255), nullable=True))
    op.add_column("service_identities", sa.Column("permissions", sa.JSON(), nullable=False, server_default="[]"))
    op.create_table("identity_roles", sa.Column("name", sa.String(40), primary_key=True))
    op.create_table("identity_permissions", sa.Column("name", sa.String(80), primary_key=True))
    op.create_table("identity_role_grants",
        sa.Column("role", sa.String(40), sa.ForeignKey("identity_roles.name"), primary_key=True),
        sa.Column("permission", sa.String(80), sa.ForeignKey("identity_permissions.name"), primary_key=True))
    op.create_table("bootstrap_state",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("login_attempts",
        sa.Column("state_hash", sa.String(64), primary_key=True),
        sa.Column("binding_hash", sa.String(64), nullable=False),
        sa.Column("nonce_hash", sa.String(64), nullable=False),
        sa.Column("verifier_ciphertext", sa.String(500), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_login_attempts_expires_at", "login_attempts", ["expires_at"])
    op.create_table("user_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("id", UUID(as_uuid=True), unique=True, nullable=False),
        sa.Column("user_id", UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", UUID(as_uuid=True), nullable=False),
        sa.Column("csrf_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(["user_id", "organization_id"], ["memberships.user_id", "memberships.organization_id"]))
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])
    op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"])


def downgrade():
    # Only use on disposable schemas: removes identity/session state.
    for table in ("user_sessions", "login_attempts", "bootstrap_state", "identity_role_grants",
                  "identity_permissions", "identity_roles"):
        op.drop_table(table)
    op.drop_column("service_identities", "permissions")
    op.drop_column("service_identities", "client_id")
    for table in ("service_identities", "users"):
        op.drop_column(table, "updated_at")
        op.drop_column(table, "created_at")
