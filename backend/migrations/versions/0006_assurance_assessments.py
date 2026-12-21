"""Add assessment findings and assurance report snapshots.

Revision ID: 0006_assurance_assessments
Revises: 0005_evidence_audit_integrity
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006_assurance_assessments"
down_revision = "0005_evidence_audit_integrity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "assurance_assessments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("system_name", sa.String(200), nullable=False),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("scope", sa.Text(), nullable=False),
        sa.Column("criteria", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        sa.Column("created_by", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_assurance_assessments_tenant_id", "assurance_assessments", ["tenant_id"])
    op.create_index("ix_assessments_tenant_status", "assurance_assessments", ["tenant_id", "status"])
    op.create_index("ix_assessments_tenant_created", "assurance_assessments", ["tenant_id", "created_at"])

    op.create_table(
        "assessment_findings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False),
        sa.Column("assessment_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("assurance_assessments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("control_reference", sa.String(200), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(30), nullable=False),
        sa.Column("recommendation", sa.Text(), nullable=False),
        sa.Column("owner", sa.String(200)),
        sa.Column("due_date", sa.Date()),
        sa.Column("status", sa.String(30), nullable=False, server_default="open"),
        sa.Column("evidence_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("evidence_records.id")),
        sa.Column("created_by", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_assessment_findings_tenant_id", "assessment_findings", ["tenant_id"])
    op.create_index("ix_findings_tenant_assessment", "assessment_findings", ["tenant_id", "assessment_id"])
    op.create_index("ix_findings_tenant_status", "assessment_findings", ["tenant_id", "status"])

    op.create_table(
        "assurance_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", sa.String(128), nullable=False),
        sa.Column("assessment_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("assurance_assessments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("report_version", sa.Integer(), nullable=False),
        sa.Column("conclusion", sa.String(40), nullable=False),
        sa.Column("executive_summary", sa.Text(), nullable=False),
        sa.Column("report_snapshot", sa.JSON(), nullable=False),
        sa.Column("snapshot_digest", sa.String(64), nullable=False),
        sa.Column("issued_by", sa.String(200), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("tenant_id", "assessment_id", "report_version",
                            name="uq_assurance_report_version"),
    )
    op.create_index("ix_assurance_reports_tenant_id", "assurance_reports", ["tenant_id"])
    op.create_index("ix_reports_tenant_assessment", "assurance_reports", ["tenant_id", "assessment_id"])


    op.execute("""
        CREATE OR REPLACE FUNCTION nexa_assurance_report_immutable() RETURNS trigger AS $function$
        BEGIN
            RAISE EXCEPTION 'assurance_reports are immutable snapshots';
        END;
        $function$ LANGUAGE plpgsql
    """)
    op.execute("""
        CREATE TRIGGER trg_assurance_report_immutable
        BEFORE UPDATE OR DELETE ON assurance_reports FOR EACH ROW
        EXECUTE FUNCTION nexa_assurance_report_immutable()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_assurance_report_immutable ON assurance_reports")
    op.execute("DROP FUNCTION IF EXISTS nexa_assurance_report_immutable()")
    op.drop_index("ix_reports_tenant_assessment", table_name="assurance_reports")
    op.drop_index("ix_assurance_reports_tenant_id", table_name="assurance_reports")
    op.drop_table("assurance_reports")
    op.drop_index("ix_findings_tenant_status", table_name="assessment_findings")
    op.drop_index("ix_findings_tenant_assessment", table_name="assessment_findings")
    op.drop_index("ix_assessment_findings_tenant_id", table_name="assessment_findings")
    op.drop_table("assessment_findings")
    op.drop_index("ix_assessments_tenant_created", table_name="assurance_assessments")
    op.drop_index("ix_assessments_tenant_status", table_name="assurance_assessments")
    op.drop_index("ix_assurance_assessments_tenant_id", table_name="assurance_assessments")
    op.drop_table("assurance_assessments")
