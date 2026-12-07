"""Versioned F01 privilege policy. Applied only by local maintenance/owner."""

from sqlalchemy import text

OWNER = "autosoc_f01_owner"
ROLES = {
    kind: "autosoc_f01_" + kind for kind in ("api", "worker", "migrator", "bootstrap")
}
TABLES = (
    "organizations",
    "branches",
    "users",
    "memberships",
    "service_identities",
    "ingestion_sources",
    "ingest_receipts",
    "security_alerts",
    "incidents",
    "outbox_events",
    "durable_jobs",
    "durable_effects",
    "audit_log",
    "identity_roles",
    "identity_permissions",
    "identity_role_grants",
    "bootstrap_state",
    "login_attempts",
    "user_sessions",
    "alembic_version",
)
API_READ = (
    "organizations",
    "users",
    "memberships",
    "service_identities",
    "security_alerts",
    "incidents",
    "ingestion_sources",
    "ingest_receipts",
    "audit_log",
    "identity_roles",
    "identity_permissions",
    "identity_role_grants",
    "login_attempts",
    "user_sessions",
    "alembic_version",
)
BOOT_READ = (
    "organizations",
    "users",
    "memberships",
    "service_identities",
    "identity_roles",
    "ingestion_sources",
    "identity_permissions",
    "identity_role_grants",
    "bootstrap_state",
    "user_sessions",
    "alembic_version",
)
GRANTS = {
    "api": {
        "SELECT": API_READ,
        "INSERT": (
            "login_attempts",
            "user_sessions",
            "audit_log",
            "security_alerts",
            "incidents",
            "outbox_events",
            "durable_jobs",
            "ingest_receipts",
        ),
        "UPDATE": {
            "memberships": ("role",),
            "login_attempts": ("consumed_at", "verifier_ciphertext"),
            "user_sessions": ("last_seen_at", "revoked_at"),
        },
    },
    "worker": {
        "SELECT": (
            "durable_jobs",
            "outbox_events",
            "incidents",
            "security_alerts",
            "durable_effects",
            "alembic_version",
        ),
        "INSERT": ("audit_log", "durable_effects"),
        "UPDATE": {
            "durable_jobs": (
                "state",
                "attempts",
                "due_at",
                "lease_until",
                "lease_token",
                "last_error",
            ),
            "incidents": ("processing_state",),
        },
    },
    "bootstrap": {
        "SELECT": BOOT_READ,
        "INSERT": (
            "organizations",
            "users",
            "memberships",
            "service_identities",
            "identity_roles",
            "ingestion_sources",
            "identity_permissions",
            "identity_role_grants",
            "bootstrap_state",
            "audit_log",
        ),
        "UPDATE": {
            "users": ("active", "updated_at"),
            "service_identities": ("active", "updated_at"),
            "ingestion_sources": ("active",),
            "user_sessions": ("revoked_at",),
        },
    },
}

# The API can inspect queue state without reading event payloads, error text or leases.
API_QUEUE_COLUMNS = {
    "outbox_events": ("id", "organization_id", "aggregate_id"),
    "durable_jobs": ("id", "event_id", "state", "attempts", "due_at"),
}


def apply_policy(conn, schema="public"):
    quote = conn.dialect.identifier_preparer.quote
    namespace = quote(schema)
    owner = quote(OWNER)
    conn.exec_driver_sql(f"ALTER SCHEMA {namespace} OWNER TO {owner}")
    conn.exec_driver_sql(f"REVOKE ALL ON SCHEMA {namespace} FROM PUBLIC")
    for kind, role in ROLES.items():
        conn.exec_driver_sql(f"GRANT USAGE ON SCHEMA {namespace} TO {quote(role)}")
    for name in TABLES:
        exists = conn.scalar(
            text("SELECT to_regclass(:name)"), {"name": schema + "." + name}
        )
        if not exists:
            continue
        table = namespace + "." + quote(name)
        conn.exec_driver_sql(f"ALTER TABLE {table} OWNER TO {owner}")
        conn.exec_driver_sql(f"REVOKE ALL ON TABLE {table} FROM PUBLIC")
        # Revoke both table-level and old column-level permissions before replay.
        columns = conn.scalars(
            text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema=:s AND table_name=:t"
            ),
            {"s": schema, "t": name},
        ).all()
        for role in ROLES.values():
            target = quote(role)
            conn.exec_driver_sql(f"REVOKE ALL ON TABLE {table} FROM {target}")
            for privilege in ("SELECT", "INSERT", "UPDATE", "REFERENCES"):
                cols = ",".join(quote(c) for c in columns)
                conn.exec_driver_sql(
                    f"REVOKE {privilege} ({cols}) ON TABLE {table} FROM {target}"
                )
    for kind, rights in GRANTS.items():
        target = quote(ROLES[kind])
        for privilege in ("SELECT", "INSERT"):
            for name in rights.get(privilege, ()):
                if conn.scalar(
                    text("SELECT to_regclass(:n)"), {"n": schema + "." + name}
                ):
                    conn.exec_driver_sql(
                        f"GRANT {privilege} ON TABLE {namespace}.{quote(name)} TO {target}"
                    )
        for name, columns in rights.get("UPDATE", {}).items():
            if conn.scalar(text("SELECT to_regclass(:n)"), {"n": schema + "." + name}):
                cols = ",".join(quote(c) for c in columns)
                conn.exec_driver_sql(
                    f"GRANT UPDATE ({cols}) ON TABLE {namespace}.{quote(name)} TO {target}"
                )
    for name, columns in API_QUEUE_COLUMNS.items():
        if conn.scalar(text("SELECT to_regclass(:n)"), {"n": schema + "." + name}):
            cols = ",".join(quote(c) for c in columns)
            conn.exec_driver_sql(
                f"GRANT SELECT ({cols}) ON TABLE {namespace}.{quote(name)} TO {quote(ROLES['api'])}"
            )
    # No operational use of SERIAL: bootstrap_state uses the explicit singleton id.
    sequences = conn.scalars(
        text(
            "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
            "WHERE n.nspname=:s AND c.relkind='S'"
        ),
        {"s": schema},
    ).all()
    for sequence in sequences:
        item = namespace + "." + quote(sequence)
        conn.exec_driver_sql(f"ALTER SEQUENCE {item} OWNER TO {owner}")
        conn.exec_driver_sql(f"REVOKE ALL ON SEQUENCE {item} FROM PUBLIC")
        for role in ROLES.values():
            conn.exec_driver_sql(f"REVOKE ALL ON SEQUENCE {item} FROM {quote(role)}")
    for creator in (OWNER,):
        for kind in ("TABLES", "SEQUENCES", "FUNCTIONS", "TYPES", "SCHEMAS"):
            conn.exec_driver_sql(
                f"ALTER DEFAULT PRIVILEGES FOR ROLE {quote(creator)} REVOKE ALL ON {kind} FROM PUBLIC"
            )
    # Existing application-defined routines are not part of the F01 contract.
    functions = conn.scalars(
        text(
            "SELECT p.oid::regprocedure::text FROM pg_proc p "
            "JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname=:s"
        ),
        {"s": schema},
    ).all()
    for signature in functions:
        conn.exec_driver_sql(f"REVOKE ALL ON ROUTINE {signature} FROM PUBLIC")
        for role in ROLES.values():
            conn.exec_driver_sql(
                f"REVOKE ALL ON ROUTINE {signature} FROM {quote(role)}"
            )
