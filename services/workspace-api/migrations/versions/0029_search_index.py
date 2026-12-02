# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Trigram indexes for GET /search. Adds indexes only; no table or row changes.

Building them reads each table once and holds back writes to it meanwhile (seconds on an office's data).

Revision ID: workspace_0029
Revises: workspace_0028
"""

import sqlalchemy as sa
from alembic import op
from dx_workspace.models import SEARCH_INDEXES
from dx_workspace.search_index import EXTENSION, FUNCTIONS

revision = "workspace_0029"
down_revision = "workspace_0028"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    if not bind.scalar(sa.text("SELECT 1 FROM pg_available_extensions WHERE name = 'pg_trgm'")):
        raise RuntimeError(
            "PostgreSQL thiếu phần mở rộng pg_trgm. Cài gói contrib đi kèm PostgreSQL (image postgres chính thức đã có "
            "sẵn; Debian, Ubuntu nằm trong gói postgresql-17) rồi chạy lại migration."
        )
    bind.exec_driver_sql(EXTENSION)
    for statement in FUNCTIONS:
        bind.exec_driver_sql(statement)
    for index in SEARCH_INDEXES:
        index.create(bind, checkfirst=True)  # a new install already has them from the first migration


def downgrade():
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    for index in SEARCH_INDEXES:
        index.drop(bind, checkfirst=True)
    # pg_trgm stays: something else in this database may use it by now.
    bind.exec_driver_sql("DROP FUNCTION IF EXISTS dx_search_labels(json)")
    bind.exec_driver_sql("DROP FUNCTION IF EXISTS dx_search_fold(text)")
