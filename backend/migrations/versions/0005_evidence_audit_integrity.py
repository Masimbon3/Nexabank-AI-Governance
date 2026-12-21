"""Add evidence registry and tamper-evident audit chains.

Revision ID: 0005_evidence_audit_integrity
Revises: 0004_risk_operations
"""
import hashlib
import json

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005_evidence_audit_integrity"
down_revision = "0004_risk_operations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("audit_events", sa.Column("sequence_number", sa.BigInteger(), nullable=True))
    op.add_column("audit_events", sa.Column("previous_hash", sa.String(64), nullable=True))
    op.add_column("audit_events", sa.Column("event_hash", sa.String(64), nullable=True))
    op.add_column("audit_events", sa.Column("canonical_payload", sa.Text(), nullable=True))
    op.add_column("audit_events", sa.Column("hash_algorithm", sa.String(20), nullable=False, server_default="sha256"))

    connection = op.get_bind()
    rows = connection.execute(sa.text("""
        SELECT id, tenant_id, actor_id, action, target_type, target_id, outcome,
               correlation_id, event_data, created_at
        FROM audit_events ORDER BY tenant_id, created_at, id
    """)).mappings().all()
    sequence_by_tenant = {}
    previous_by_tenant = {}
    for row in rows:
        tenant = row["tenant_id"]
        sequence = sequence_by_tenant.get(tenant, 0) + 1
        previous = previous_by_tenant.get(tenant)
        payload = {
            "id": str(row["id"]), "tenant_id": tenant, "actor_id": row["actor_id"],
            "action": row["action"], "target_type": row["target_type"],
            "target_id": row["target_id"], "outcome": row["outcome"],
            "correlation_id": row["correlation_id"], "event_data": row["event_data"] or {},
            "created_at": row["created_at"].isoformat() if row["created_at"] else None,
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        digest = hashlib.sha256(f"{previous or ''}{canonical}".encode("utf-8")).hexdigest()
        connection.execute(sa.text("""
            UPDATE audit_events SET sequence_number=:seq, previous_hash=:prev,
                event_hash=:digest, canonical_payload=:payload WHERE id=:id
        """), {"seq": sequence, "prev": previous, "digest": digest, "payload": canonical, "id": row["id"]})
        sequence_by_tenant[tenant] = sequence
        previous_by_tenant[tenant] = digest

    op.alter_column("audit_events", "sequence_number", nullable=False)
    op.alter_column("audit_events", "event_hash", nullable=False)
    op.alter_column("audit_events", "canonical_payload", nullable=False)
    op.create_unique_constraint("uq_audit_tenant_sequence", "audit_events", ["tenant_id", "sequence_number"])
    op.create_index("ix_audit_events_tenant_sequence", "audit_events", ["tenant_id", "sequence_number"])

    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    op.execute("""
        CREATE OR REPLACE FUNCTION nexa_audit_chain_before_insert() RETURNS trigger AS $$
        DECLARE last_sequence bigint;
        DECLARE last_hash text;
        BEGIN
            PERFORM pg_advisory_xact_lock(hashtextextended(NEW.tenant_id, 0));
            SELECT sequence_number, event_hash INTO last_sequence, last_hash
            FROM audit_events WHERE tenant_id = NEW.tenant_id
            ORDER BY sequence_number DESC LIMIT 1;
            NEW.sequence_number := COALESCE(last_sequence, 0) + 1;
            NEW.previous_hash := last_hash;
            NEW.hash_algorithm := 'sha256';
            NEW.canonical_payload := jsonb_build_object(
                'id', NEW.id::text, 'tenant_id', NEW.tenant_id, 'actor_id', NEW.actor_id,
                'action', NEW.action, 'target_type', NEW.target_type, 'target_id', NEW.target_id,
                'outcome', NEW.outcome, 'correlation_id', NEW.correlation_id,
                'event_data', NEW.event_data, 'created_at', NEW.created_at
            )::text;
            NEW.event_hash := encode(digest(convert_to(COALESCE(NEW.previous_hash, '') ||
                NEW.canonical_payload, 'UTF8'), 'sha256'), 'hex');
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
    """)
    op.execute("""
        CREATE TRIGGER trg_audit_chain_before_insert
        BEFORE INSERT ON audit_events FOR EACH ROW
        EXECUTE FUNCTION nexa_audit_chain_before_insert()
    """)
    op.execute("""
        CREATE OR REPLACE FUNCTION nexa_audit_immutable() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'audit_events are append-only';
        END;
        $$ LANGUAGE plpgsql
    """)
    op.execute("""
        CREATE TRIGGER trg_audit_immutable
        BEFORE UPDATE OR DELETE ON audit_events FOR EACH ROW
        EXECUTE FUNCTION nexa_audit_immutable()
    """)

    op.create_table(
        "evidence_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False),
        sa.Column("evidence_type", sa.String(100), nullable=False),
        sa.Column("source_system", sa.String(200), nullable=False),
        sa.Column("source_reference", sa.String(500)),
        sa.Column("content_digest", sa.String(64), nullable=False),
        sa.Column("media_type", sa.String(150)),
        sa.Column("observed_at", sa.DateTime(timezone=True)),
        sa.Column("recorded_by", sa.String(200), nullable=False),
        sa.Column("integrity_status", sa.String(30), nullable=False, server_default="unverified"),
        sa.Column("metadata", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_evidence_records_tenant_id", "evidence_records", ["tenant_id"])
    op.create_index("ix_evidence_tenant_created", "evidence_records", ["tenant_id", "created_at"])
    op.create_index("ix_evidence_tenant_digest", "evidence_records", ["tenant_id", "content_digest"])
    op.create_table(
        "evidence_control_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False),
        sa.Column("evidence_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("control_reference", sa.String(200), nullable=False),
        sa.Column("policy_id", postgresql.UUID(as_uuid=True)),
        sa.Column("policy_version", sa.Integer()),
        sa.Column("risk_id", postgresql.UUID(as_uuid=True)),
        sa.Column("incident_id", postgresql.UUID(as_uuid=True)),
        sa.Column("created_by", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("tenant_id", "evidence_id", "control_reference", name="uq_evidence_control_link"),
    )
    op.create_index("ix_evidence_control_links_tenant_id", "evidence_control_links", ["tenant_id"])
    op.create_index("ix_evidence_links_tenant_control", "evidence_control_links", ["tenant_id", "control_reference"])


def downgrade() -> None:
    op.drop_index("ix_evidence_links_tenant_control", table_name="evidence_control_links")
    op.drop_index("ix_evidence_control_links_tenant_id", table_name="evidence_control_links")
    op.drop_table("evidence_control_links")
    op.drop_index("ix_evidence_tenant_digest", table_name="evidence_records")
    op.drop_index("ix_evidence_tenant_created", table_name="evidence_records")
    op.drop_index("ix_evidence_records_tenant_id", table_name="evidence_records")
    op.drop_table("evidence_records")
    op.execute("DROP TRIGGER IF EXISTS trg_audit_immutable ON audit_events")
    op.execute("DROP TRIGGER IF EXISTS trg_audit_chain_before_insert ON audit_events")
    op.execute("DROP FUNCTION IF EXISTS nexa_audit_immutable()")
    op.execute("DROP FUNCTION IF EXISTS nexa_audit_chain_before_insert()")
    op.drop_index("ix_audit_events_tenant_sequence", table_name="audit_events")
    op.drop_constraint("uq_audit_tenant_sequence", "audit_events", type_="unique")
    op.drop_column("audit_events", "hash_algorithm")
    op.drop_column("audit_events", "canonical_payload")
    op.drop_column("audit_events", "event_hash")
    op.drop_column("audit_events", "previous_hash")
    op.drop_column("audit_events", "sequence_number")
