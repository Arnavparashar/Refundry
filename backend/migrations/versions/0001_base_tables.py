"""Users, sessions, payments, cases and case history."""

from alembic import context, op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = """
CREATE TABLE users (
    id UUID NOT NULL CONSTRAINT pk_users PRIMARY KEY,
    username TEXT NOT NULL CONSTRAINT uq_users_username UNIQUE,
    display_name TEXT NOT NULL,
    role TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    CONSTRAINT ck_users_username
        CHECK (username = btrim(username) AND char_length(username) BETWEEN 1 AND 64),
    CONSTRAINT ck_users_username_lower CHECK (username = lower(username)),
    CONSTRAINT ck_users_display_name
        CHECK (display_name = btrim(display_name) AND char_length(display_name) BETWEEN 1 AND 120),
    CONSTRAINT ck_users_role CHECK (role IN ('STAFF', 'APPROVER'))
);

CREATE TABLE sessions (
    id UUID NOT NULL CONSTRAINT pk_sessions PRIMARY KEY,
    user_id UUID NOT NULL CONSTRAINT fk_sessions_user_id REFERENCES users (id),
    token_hash BYTEA NOT NULL CONSTRAINT uq_sessions_token_hash UNIQUE,
    created_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT ck_sessions_token_hash CHECK (octet_length(token_hash) = 32)
);
CREATE INDEX ix_sessions_expires_at ON sessions (expires_at);

CREATE TABLE payments (
    id UUID NOT NULL CONSTRAINT pk_payments PRIMARY KEY,
    reference TEXT NOT NULL CONSTRAINT uq_payments_reference UNIQUE,
    amount_paise BIGINT NOT NULL,
    payment_type TEXT NOT NULL,
    payer_name TEXT NOT NULL,
    payer_upi_id TEXT NOT NULL,
    payee_name TEXT NOT NULL,
    payee_upi_id TEXT NOT NULL,
    paid_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT ck_payments_reference CHECK (reference ~ '^[0-9]{12}$'),
    CONSTRAINT ck_payments_amount_paise CHECK (amount_paise > 0),
    CONSTRAINT ck_payments_payment_type CHECK (payment_type IN ('PERSON', 'MERCHANT')),
    CONSTRAINT ck_payments_payer_name
        CHECK (payer_name = btrim(payer_name) AND char_length(payer_name) BETWEEN 1 AND 120),
    CONSTRAINT ck_payments_payee_name
        CHECK (payee_name = btrim(payee_name) AND char_length(payee_name) BETWEEN 1 AND 120),
    CONSTRAINT ck_payments_payer_upi_id
        CHECK (payer_upi_id ~ '^[^@[:space:]]+@[^@[:space:]]+$'),
    CONSTRAINT ck_payments_payee_upi_id
        CHECK (payee_upi_id ~ '^[^@[:space:]]+@[^@[:space:]]+$')
);
CREATE INDEX ix_payments_amount_paise ON payments (amount_paise);
CREATE INDEX ix_payments_paid_at ON payments (paid_at);

CREATE TABLE payment_events (
    id UUID NOT NULL CONSTRAINT pk_payment_events PRIMARY KEY,
    payment_id UUID NOT NULL CONSTRAINT fk_payment_events_payment_id REFERENCES payments (id),
    kind TEXT NOT NULL,
    outcome TEXT NOT NULL,
    amount_paise BIGINT NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT ck_payment_events_kind CHECK (kind IN ('DEBIT', 'CREDIT', 'REVERSAL')),
    CONSTRAINT ck_payment_events_outcome CHECK (outcome IN ('SUCCEEDED', 'FAILED')),
    CONSTRAINT ck_payment_events_amount_paise CHECK (amount_paise > 0)
);
CREATE INDEX ix_payment_events_payment_id ON payment_events (payment_id);
CREATE UNIQUE INDEX uq_payment_events_one_success ON payment_events (payment_id, kind)
    WHERE outcome = 'SUCCEEDED';

CREATE SEQUENCE case_reference_seq;

CREATE TABLE cases (
    id UUID NOT NULL CONSTRAINT pk_cases PRIMARY KEY,
    reference TEXT NOT NULL CONSTRAINT uq_cases_reference UNIQUE,
    customer_name TEXT NOT NULL,
    complaint TEXT NOT NULL,
    reported_payment_reference TEXT,
    payment_id UUID
        CONSTRAINT uq_cases_payment_id UNIQUE
        CONSTRAINT fk_cases_payment_id REFERENCES payments (id),
    status TEXT NOT NULL,
    assignee_id UUID CONSTRAINT fk_cases_assignee_id REFERENCES users (id),
    created_by_id UUID NOT NULL CONSTRAINT fk_cases_created_by_id REFERENCES users (id),
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT ck_cases_reference CHECK (reference ~ '^RF-[0-9]{6,}$'),
    CONSTRAINT ck_cases_customer_name
        CHECK (customer_name = btrim(customer_name)
               AND char_length(customer_name) BETWEEN 2 AND 120),
    CONSTRAINT ck_cases_complaint
        CHECK (complaint = btrim(complaint) AND char_length(complaint) BETWEEN 10 AND 4000),
    CONSTRAINT ck_cases_reported_payment_reference
        CHECK (reported_payment_reference ~ '^[0-9]{12}$'),
    CONSTRAINT ck_cases_status
        CHECK (status IN ('NEW', 'INVESTIGATING', 'AWAITING_APPROVAL', 'APPROVED', 'REFUNDED',
                          'REJECTED', 'CLOSED')),
    CONSTRAINT ck_cases_investigating_assignee
        CHECK (status <> 'INVESTIGATING' OR assignee_id IS NOT NULL)
);
CREATE INDEX ix_cases_created_at_id ON cases (created_at, id);

CREATE TABLE case_events (
    id UUID NOT NULL CONSTRAINT pk_case_events PRIMARY KEY,
    position BIGINT GENERATED ALWAYS AS IDENTITY,
    case_id UUID NOT NULL CONSTRAINT fk_case_events_case_id REFERENCES cases (id),
    actor_id UUID NOT NULL CONSTRAINT fk_case_events_actor_id REFERENCES users (id),
    kind TEXT NOT NULL,
    details JSONB NOT NULL,
    request_id TEXT NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT ck_case_events_kind
        CHECK (kind IN ('CASE_CREATED', 'INVESTIGATION_STARTED', 'PAYMENT_LINKED')),
    CONSTRAINT ck_case_events_details CHECK (jsonb_typeof(details) = 'object'),
    CONSTRAINT ck_case_events_request_id
        CHECK (request_id = btrim(request_id) AND char_length(request_id) BETWEEN 1 AND 64)
);
CREATE INDEX ix_case_events_case_id_position ON case_events (case_id, position);
"""

# Only what the API does today. case_events is append-only: no UPDATE, DELETE or TRUNCATE.
GRANTS = """
GRANT USAGE ON SCHEMA public TO {role};
GRANT SELECT ON users TO {role};
GRANT SELECT, INSERT, DELETE ON sessions TO {role};
GRANT SELECT ON payments, payment_events TO {role};
GRANT SELECT, INSERT ON cases TO {role};
GRANT UPDATE (payment_id, status, assignee_id, updated_at) ON cases TO {role};
GRANT USAGE ON SEQUENCE case_reference_seq TO {role};
GRANT SELECT, INSERT ON case_events TO {role};
"""


def upgrade() -> None:
    quote = op.get_bind().dialect.identifier_preparer.quote
    op.execute(TABLES)
    op.execute(GRANTS.format(role=quote(context.config.attributes["app_role"])))


def downgrade() -> None:
    op.execute("DROP TABLE case_events, cases, payment_events, payments, sessions, users")
    op.execute("DROP SEQUENCE case_reference_seq")
