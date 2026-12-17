"""SRS baseline schema with GiST exclusion constraints and immutable audit/financial triggers.

Revision ID: 20261213_0001
Revises:
Create Date: 2026-12-13
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

from app.core.database import Base
import app.models  # noqa: F401

revision = "20261213_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    op.execute(sa.text("CREATE EXTENSION IF NOT EXISTS btree_gist"))
    op.execute(sa.text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))

    Base.metadata.create_all(bind=bind)

    # Trigram indexes for fast Latin & Khmer guest search (Section 10.7, NFR-LOC-002)
    op.execute(
        sa.text(
            "CREATE INDEX IF NOT EXISTS ix_guests_trgm_name ON guests "
            "USING gin ((first_name || ' ' || last_name || ' ' || COALESCE(name_km, '')) gin_trgm_ops)"
        )
    )

    # Immutable audit log & financial delete-protection triggers (FR-AUD-010, NFR-INT-008, NFR-SEC-011)
    op.execute(
        sa.text(
            """
            CREATE OR REPLACE FUNCTION hms_prevent_audit_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'audit_logs is immutable: % is prohibited (FR-AUD-010)', TG_OP;
            END;
            $$ LANGUAGE plpgsql;
            """
        )
    )
    op.execute(sa.text("DROP TRIGGER IF EXISTS trg_audit_logs_immutable ON audit_logs"))
    op.execute(
        sa.text(
            """
            CREATE TRIGGER trg_audit_logs_immutable
            BEFORE UPDATE OR DELETE ON audit_logs
            FOR EACH ROW EXECUTE FUNCTION hms_prevent_audit_mutation()
            """
        )
    )
    op.execute(
        sa.text(
            """
            CREATE OR REPLACE FUNCTION hms_prevent_financial_delete()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'Financial ledger % records cannot be physically deleted (BR-024)', TG_TABLE_NAME;
            END;
            $$ LANGUAGE plpgsql;
            """
        )
    )
    for tbl in ("folio_charges", "payments", "invoices", "refunds", "inventory_transactions"):
        op.execute(sa.text(f"DROP TRIGGER IF EXISTS trg_{tbl}_no_delete ON {tbl}"))
        op.execute(
            sa.text(
                f"""
                CREATE TRIGGER trg_{tbl}_no_delete
                BEFORE DELETE ON {tbl}
                FOR EACH ROW EXECUTE FUNCTION hms_prevent_financial_delete()
                """
            )
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in ("folio_charges", "payments", "invoices", "refunds", "inventory_transactions"):
        op.execute(sa.text(f"DROP TRIGGER IF EXISTS trg_{tbl}_no_delete ON {tbl}"))
    op.execute(sa.text("DROP TRIGGER IF EXISTS trg_audit_logs_immutable ON audit_logs"))
    op.execute(sa.text("DROP FUNCTION IF EXISTS hms_prevent_financial_delete()"))
    op.execute(sa.text("DROP FUNCTION IF EXISTS hms_prevent_audit_mutation()"))
    Base.metadata.drop_all(bind=bind)
