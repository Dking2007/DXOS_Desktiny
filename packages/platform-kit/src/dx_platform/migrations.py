# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""Run a service's migrations from its alembic `env.py`, so that rolling back to an older release works.

Migrations only add (docs/operations.md), so an older release runs on a database a newer release has upgraded. Plain
`alembic upgrade head` would still stop there, on a revision the older code has never heard of, and with it every
service that waits for the migrate job. Here an upgrade on such a database says so and changes nothing; every other
command (downgrade, stamp, current, --sql) is left to alembic as it is.
"""

import sys

from alembic import context
from alembic.runtime.environment import EnvironmentContext
from alembic.runtime.migration import MigrationContext
from alembic.util import CommandError
from sqlalchemy.engine import Connection


def newer_revisions(env: EnvironmentContext, connection: Connection) -> list[str]:
    """Revisions the database is at that this code's migration scripts do not know."""
    unknown = []
    current = MigrationContext.configure(connection).get_current_heads()
    # That read began a transaction on its own. Left open, alembic's begin_transaction() would run the migrations
    # inside it and never commit them: the connection closes, everything is rolled back. End it here.
    if connection.in_transaction():
        connection.rollback()
    for revision in current:
        try:
            known = env.script.get_revision(revision) is not None
        except CommandError:  # alembic's "Can't locate revision identified by …"
            known = False
        if not known:
            unknown.append(revision)
    return unknown


def run_migrations(connection: Connection, **options) -> None:
    """`context.configure(connection=…, **options)` then run, except an upgrade of a database already newer than the code."""
    env: EnvironmentContext = context._proxy  # the object `alembic.context` stands for while env.py runs
    upgrade = getattr(env.context_opts.get("fn"), "__name__", "") == "upgrade"
    newer = newer_revisions(env, connection) if upgrade else []
    if newer:
        print(
            f"CSDL đang ở revision {', '.join(newer)}, mới hơn bản mã này (bản mới hơn đã nâng rồi lùi lại). "
            "Migration chỉ thêm nên bản này vẫn chạy được trên CSDL đó; không nâng gì.",
            file=sys.stderr,
        )
        return
    env.configure(connection=connection, **options)
    with env.begin_transaction():
        env.run_migrations()
