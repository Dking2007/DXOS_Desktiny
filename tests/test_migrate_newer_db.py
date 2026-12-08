# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""#168: after rolling back to an older release, its migrate job meets a database a newer release has upgraded."""

import textwrap

import pytest
from alembic import command
from alembic.config import Config
from alembic.util import CommandError
from sqlalchemy import create_engine, text

ENV = '''
from alembic import context
from dx_platform.migrations import run_migrations
from sqlalchemy import create_engine

with create_engine(context.config.get_main_option("sqlalchemy.url")).connect() as connection:
    run_migrations(connection)  # no commit here, like the services' env.py: run_migrations must commit itself
'''
REVISION = '''
revision = "r1"
down_revision = None

from alembic import op
import sqlalchemy as sa


def upgrade():
    op.create_table("ghi_chu", sa.Column("id", sa.Integer, primary_key=True))


def downgrade():
    op.drop_table("ghi_chu")
'''


@pytest.fixture
def setup(tmp_path):
    (tmp_path / "versions").mkdir()
    (tmp_path / "env.py").write_text(ENV, encoding="utf-8")
    (tmp_path / "versions" / "r1.py").write_text(textwrap.dedent(REVISION), encoding="utf-8")
    url = f"sqlite:///{(tmp_path / 'db.sqlite').as_posix()}"
    config = Config()
    config.set_main_option("script_location", str(tmp_path))
    config.set_main_option("sqlalchemy.url", url)
    return config, create_engine(url)


def version(engine):
    with engine.connect() as connection:
        return connection.execute(text("SELECT version_num FROM alembic_version")).scalar()


def test_upgrade_still_runs_on_a_database_the_code_knows(setup):
    config, engine = setup
    command.upgrade(config, "head")
    assert version(engine) == "r1"
    command.upgrade(config, "head")  # nothing to do, no error
    assert version(engine) == "r1"


def test_upgrade_of_a_newer_database_says_so_and_changes_nothing(setup, capsys):
    config, engine = setup
    command.upgrade(config, "head")
    with engine.begin() as connection:
        connection.execute(text("UPDATE alembic_version SET version_num = 'r9'"))
    command.upgrade(config, "head")
    assert version(engine) == "r9"
    assert "CSDL đang ở revision r9, mới hơn bản mã này" in capsys.readouterr().err


def test_other_commands_still_refuse_an_unknown_revision(setup):
    config, engine = setup
    command.upgrade(config, "head")
    with engine.begin() as connection:
        connection.execute(text("UPDATE alembic_version SET version_num = 'r9'"))
    with pytest.raises(CommandError):
        command.downgrade(config, "base")
    assert version(engine) == "r9"
