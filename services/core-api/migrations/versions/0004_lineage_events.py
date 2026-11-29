# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Lineage events (OpenLineage run events with data-quality facets). Adds a table only.

Revision ID: core_0004
Revises: core_0003
"""

import sqlalchemy as sa
from alembic import op

revision = "core_0004"
down_revision = "core_0003"
branch_labels = None
depends_on = None


def upgrade():
    # core_0001 builds tables from the current models, so a fresh database already has this one.
    if "lineage_events" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table(
        "lineage_events",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("application", sa.String(80), nullable=False),
        sa.Column("job", sa.String(120), nullable=False),
        sa.Column("run_id", sa.String(36), nullable=False),
        sa.Column("event_type", sa.String(20), nullable=False),
        sa.Column("inputs", sa.JSON(), nullable=False),
        sa.Column("outputs", sa.JSON(), nullable=False),
        sa.Column("facets", sa.JSON(), nullable=False),
    )
    for column in ("application", "job", "run_id"):
        op.create_index(f"ix_lineage_events_{column}", "lineage_events", [column])


def downgrade():
    op.drop_table("lineage_events")
