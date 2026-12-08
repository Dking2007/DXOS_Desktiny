# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""When and by whom each file was attached to a dossier.

Existing dossiers get no rows: readers show the dossier's creation time for those files and say the time
was not recorded, and the first change to the file list records them with that time.

Revision ID: workspace_0029
Revises: workspace_0028
"""

import sqlalchemy as sa
from alembic import op
from dx_workspace.models import Base

revision = "workspace_0029"
down_revision = "workspace_0028"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if "case_files" not in set(sa.inspect(bind).get_table_names()):
        Base.metadata.tables["case_files"].create(bind)


def downgrade():
    bind = op.get_bind()
    if "case_files" in set(sa.inspect(bind).get_table_names()):
        Base.metadata.tables["case_files"].drop(bind)
