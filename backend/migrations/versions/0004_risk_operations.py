"""Add risk, security signal and incident operations.

Revision ID: 0004_risk_operations
Revises: 0003_policy_engine
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004_risk_operations"
down_revision = "0003_policy_engine"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "risk_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tenant_id", sa.String(128), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("owner", sa.String(200), nullable=False),
        sa.Column("asset_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("likelihood", sa.Integer(), nullable=False),
        sa.Column("impact", sa.Integer(), nullable=False),
        sa.Column("residual_likelihood", sa.Integer(), nullable=False),
        sa.Column("residual_impact", sa.Integer(), nullable=False),
        sa.Column("inherent_score", sa.Integer(), nullable=False),
        sa.Column("residual_score", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="open"),
        sa.Column("treatment_plan", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_risk_records_tenant_id", "risk_records", ["tenant_id"])
    op.create_index("ix_risks_tenant_status", "risk_records", ["tenant_id", "status"])
    op.create_index("ix_risks_tenant_score", "risk_records", ["tenant_id", "inherent_score"])

    op.create_table(
        "security_signals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tenant_id", sa.String(128), nullable=False),
        sa.Column("source", sa.String(100), nullable=False),
        sa.Column("signal_type", sa.String(100), nullable=False),
        sa.Column("severity", sa.String(30), nullable=False),
        sa.Column("summary", sa.String(500), nullable=False),
        sa.Column("asset_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("external_reference", sa.String(200), nullable=True),
        sa.Column("details_digest", sa.String(64), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="new"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_security_signals_tenant_id", "security_signals", ["tenant_id"])
    op.create_index("ix_signals_tenant_created", "security_signals", ["tenant_id", "created_at"])
    op.create_index("ix_signals_tenant_severity", "security_signals", ["tenant_id", "severity"])

    op.create_table(
        "incidents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tenant_id", sa.String(128), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(30), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="open"),
        sa.Column("assignee", sa.String(200), nullable=True),
        sa.Column(
            "source_signal_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("security_signals.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("resolution", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_incidents_tenant_id", "incidents", ["tenant_id"])
    op.create_index("ix_incidents_tenant_status", "incidents", ["tenant_id", "status"])
    op.create_index("ix_incidents_tenant_created", "incidents", ["tenant_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_incidents_tenant_created", table_name="incidents")
    op.drop_index("ix_incidents_tenant_status", table_name="incidents")
    op.drop_index("ix_incidents_tenant_id", table_name="incidents")
    op.drop_table("incidents")
    op.drop_index("ix_signals_tenant_severity", table_name="security_signals")
    op.drop_index("ix_signals_tenant_created", table_name="security_signals")
    op.drop_index("ix_security_signals_tenant_id", table_name="security_signals")
    op.drop_table("security_signals")
    op.drop_index("ix_risks_tenant_score", table_name="risk_records")
    op.drop_index("ix_risks_tenant_status", table_name="risk_records")
    op.drop_index("ix_risk_records_tenant_id", table_name="risk_records")
    op.drop_table("risk_records")
