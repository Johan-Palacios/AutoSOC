"""Versioned ingestion receipts, source grants and idempotent worker effects.

Revision ID: 0004
Revises: 0003
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_unique_constraint("uq_service_identities_id_org", "service_identities",
                                ["id", "organization_id"])
    op.add_column("security_alerts", sa.Column("suggested_severity", sa.String(10), nullable=True))
    op.add_column("security_alerts", sa.Column("human_review_state", sa.String(20), nullable=False,
                                                server_default="pending"))
    op.add_column("security_alerts", sa.Column("source_event", sa.JSON(), nullable=False,
                                                server_default=sa.text("'{}'")))
    op.add_column("incidents", sa.Column("processing_state", sa.String(20), nullable=False,
                                         server_default="pending"))
    op.create_index("ix_durable_jobs_state_due_lease", "durable_jobs", ["state", "due_at", "lease_until"])
    op.create_table(
        "ingestion_sources",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("service_identity_id", UUID(as_uuid=True), nullable=False),
        sa.Column("kind", sa.String(80), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["service_identity_id", "organization_id"],
                                ["service_identities.id", "service_identities.organization_id"],
                                name="fk_ingestion_sources_service_org"),
        sa.UniqueConstraint("organization_id", "id", name="uq_ingestion_sources_org_id"),
    )
    op.create_table(
        "ingest_receipts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("source_id", UUID(as_uuid=True), nullable=False),
        sa.Column("external_id", sa.String(256), nullable=False),
        sa.Column("idempotency_key_hash", sa.String(64), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("event_id", UUID(as_uuid=True), nullable=False),
        sa.Column("alert_id", UUID(as_uuid=True), nullable=False),
        sa.Column("case_id", UUID(as_uuid=True), nullable=False),
        sa.Column("correlation_id", UUID(as_uuid=True), nullable=False),
        sa.Column("server_received_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["source_id", "organization_id"],
                                ["ingestion_sources.id", "ingestion_sources.organization_id"],
                                name="fk_ingest_receipts_source_org"),
        sa.ForeignKeyConstraint(["alert_id"], ["security_alerts.id"], name="fk_ingest_receipts_alert",
                                deferrable=True, initially="DEFERRED"),
        sa.ForeignKeyConstraint(["case_id"], ["incidents.id"], name="fk_ingest_receipts_case",
                                deferrable=True, initially="DEFERRED"),
        sa.UniqueConstraint("organization_id", "source_id", "external_id", name="uq_ingest_external"),
        sa.UniqueConstraint("organization_id", "source_id", "idempotency_key_hash", name="uq_ingest_idempotency"),
        sa.UniqueConstraint("event_id", name="uq_ingest_event"),
    )
    op.create_index("ix_ingest_receipts_alert_id", "ingest_receipts", ["alert_id"])
    op.create_index("ix_ingest_receipts_case_id", "ingest_receipts", ["case_id"])
    op.create_table(
        "durable_effects",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("event_id", UUID(as_uuid=True), sa.ForeignKey("outbox_events.id"), nullable=False),
        sa.Column("handler_key", sa.String(120), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("organization_id", "event_id", "handler_key", name="uq_durable_effect_key"),
    )


def downgrade():
    db = op.get_bind()
    for table in ("ingest_receipts", "durable_effects", "ingestion_sources"):
        if db.scalar(sa.text(f"SELECT EXISTS (SELECT 1 FROM {table})")):
            raise RuntimeError("F01-B ingestion data exists; downgrade is safe only on a disposable database")
    if db.scalar(sa.text("SELECT EXISTS (SELECT 1 FROM security_alerts "
                         "WHERE source_event::text <> '{}' OR suggested_severity IS NOT NULL "
                         "OR human_review_state <> 'pending')")):
        raise RuntimeError("F01-B alert data exists; refusing a data-losing downgrade")
    if db.scalar(sa.text("SELECT EXISTS (SELECT 1 FROM incidents WHERE processing_state <> 'pending')")):
        raise RuntimeError("F01-B processing data exists; refusing a data-losing downgrade")
    op.drop_table("durable_effects")
    op.drop_index("ix_ingest_receipts_case_id", table_name="ingest_receipts")
    op.drop_index("ix_ingest_receipts_alert_id", table_name="ingest_receipts")
    op.drop_table("ingest_receipts")
    op.drop_table("ingestion_sources")
    op.drop_index("ix_durable_jobs_state_due_lease", table_name="durable_jobs")
    op.drop_column("incidents", "processing_state")
    op.drop_column("security_alerts", "source_event")
    op.drop_column("security_alerts", "human_review_state")
    op.drop_column("security_alerts", "suggested_severity")
    op.drop_constraint("uq_service_identities_id_org", "service_identities", type_="unique")
