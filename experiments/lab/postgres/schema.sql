CREATE TABLE IF NOT EXISTS assets (
    organization_id uuid NOT NULL,
    connector_id uuid NOT NULL,
    agent_id text NOT NULL,
    PRIMARY KEY (organization_id, connector_id, agent_id)
);

CREATE TABLE IF NOT EXISTS inbox (
    event_id uuid PRIMARY KEY,
    organization_id uuid NOT NULL,
    connector_id uuid NOT NULL,
    external_id text NOT NULL,
    source_hash text NOT NULL,
    envelope jsonb NOT NULL,
    evidence jsonb NOT NULL,
    synthetic boolean NOT NULL,
    inserted_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (organization_id, connector_id, external_id)
);

CREATE TABLE IF NOT EXISTS cases (
    incident_id uuid PRIMARY KEY REFERENCES inbox(event_id),
    severity text NOT NULL,
    analysis_status text NOT NULL DEFAULT 'analysis_pending',
    analysis jsonb
);

CREATE TABLE IF NOT EXISTS jobs (
    job_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id uuid NOT NULL REFERENCES inbox(event_id),
    kind text NOT NULL CHECK (kind IN ('create_case', 'analyze', 'notify')),
    state text NOT NULL DEFAULT 'pending' CHECK (state IN ('pending','leased','done','failed')),
    attempts integer NOT NULL DEFAULT 0,
    due_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    lease_until timestamptz,
    lease_token uuid,
    last_error text,
    UNIQUE (event_id, kind)
);

CREATE INDEX IF NOT EXISTS jobs_pending_due ON jobs (kind, due_at, job_id)
    WHERE state = 'pending';
CREATE INDEX IF NOT EXISTS jobs_leased_until ON jobs (kind, lease_until)
    WHERE state = 'leased';

CREATE TABLE IF NOT EXISTS audit (
    audit_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id uuid NOT NULL REFERENCES inbox(event_id),
    correlation_id uuid NOT NULL,
    action text NOT NULL,
    at_utc timestamptz NOT NULL DEFAULT clock_timestamp()
);
