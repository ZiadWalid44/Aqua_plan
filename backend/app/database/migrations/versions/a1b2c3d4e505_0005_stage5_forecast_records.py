"""0005_stage5_forecast_records

Revision ID: a1b2c3d4e505
Revises: 986a1d9a2401
Create Date: 2026-12-14 21:40:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "a1b2c3d4e505"
down_revision = "986a1d9a2401"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "forecast_audit_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("forecast_id", sa.String(length=64), nullable=False),
        sa.Column("method_key", sa.String(length=64), nullable=False),
        sa.Column("model_id", sa.String(length=64), nullable=False),
        sa.Column("model_version", sa.String(length=32), nullable=False),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("prediction_value", sa.Float(), nullable=False),
        sa.Column("lower_bound", sa.Float(), nullable=False),
        sa.Column("upper_bound", sa.Float(), nullable=False),
        sa.Column("confidence_level", sa.Float(), nullable=False),
        sa.Column("calibration_id", sa.String(length=64), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_forecast_audit_records_id", "forecast_audit_records", ["id"], unique=False)
    op.create_index("ix_forecast_audit_records_forecast_id", "forecast_audit_records", ["forecast_id"], unique=True)
    op.create_index("ix_forecast_audit_records_method_key", "forecast_audit_records", ["method_key"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_forecast_audit_records_method_key", table_name="forecast_audit_records")
    op.drop_index("ix_forecast_audit_records_forecast_id", table_name="forecast_audit_records")
    op.drop_index("ix_forecast_audit_records_id", table_name="forecast_audit_records")
    op.drop_table("forecast_audit_records")
