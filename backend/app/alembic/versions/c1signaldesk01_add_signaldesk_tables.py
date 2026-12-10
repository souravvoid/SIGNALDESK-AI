"""add SignalDesk tables

Revision ID: c1signaldesk01
Revises: fe56fa70289e
Create Date: 2026-12-10
"""

import sqlalchemy as sa
from alembic import op

revision = "c1signaldesk01"
down_revision = "fe56fa70289e"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "signaldesk_report",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("provenance", sa.String(16), nullable=False),
        sa.Column("model_id", sa.String(128), nullable=True),
        sa.Column("data_as_of", sa.DateTime(timezone=True), nullable=True),
        sa.Column("statistics", sa.JSON(), nullable=False),
        sa.Column("bull", sa.JSON(), nullable=True),
        sa.Column("bear", sa.JSON(), nullable=True),
        sa.Column("risk", sa.JSON(), nullable=True),
        sa.Column("verdict", sa.JSON(), nullable=True),
        sa.Column("baseline_verdict", sa.JSON(), nullable=True),
        sa.Column("gaps", sa.JSON(), nullable=False),
        sa.Column("held_by_guard", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_signaldesk_report_symbol", "signaldesk_report", ["symbol"]
    )
    op.create_table(
        "signaldesk_evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("report_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_id", sa.String(16), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("source", sa.String(128), nullable=False),
        sa.Column("source_url", sa.String(1024), nullable=True),
        sa.Column("trust", sa.String(32), nullable=False),
        sa.Column("title", sa.String(512), nullable=False),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejected", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.String(512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["report_id"], ["signaldesk_report.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_signaldesk_evidence_report_id",
        "signaldesk_evidence",
        ["report_id"],
    )
    op.create_table(
        "signaldesk_portfolio",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("cash_inr", sa.Numeric(18, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "signaldesk_position",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("portfolio_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("avg_cost_inr", sa.Numeric(18, 2), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["portfolio_id"], ["signaldesk_portfolio.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_signaldesk_position_portfolio_id",
        "signaldesk_position",
        ["portfolio_id"],
    )
    op.create_index("ix_signaldesk_position_symbol", "signaldesk_position", ["symbol"])
    op.create_table(
        "signaldesk_paper_order",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("portfolio_id", sa.Integer(), nullable=False),
        sa.Column("symbol", sa.String(32), nullable=False),
        sa.Column("side", sa.String(8), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("price_inr", sa.Numeric(18, 2), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("reject_rule", sa.String(32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["portfolio_id"], ["signaldesk_portfolio.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_signaldesk_paper_order_portfolio_id",
        "signaldesk_paper_order",
        ["portfolio_id"],
    )


def downgrade() -> None:
    op.drop_table("signaldesk_paper_order")
    op.drop_table("signaldesk_position")
    op.drop_table("signaldesk_portfolio")
    op.drop_table("signaldesk_evidence")
    op.drop_table("signaldesk_report")
