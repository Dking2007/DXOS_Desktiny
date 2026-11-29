# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny contributors
"""DB-backed runtime reconciler. Safe to run multiple processes with PostgreSQL row locks."""

import logging
import signal
import time

from dx_platform.config import Settings
from dx_platform.database import make_engine
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import lake
from .models import Run
from .storage import BlobStore
from .workflow import advance

logger = logging.getLogger("dx.core.worker")
stopping = False


def tick(engine):
    with Session(engine) as db:
        rows = list(
            db.scalars(
                select(Run)
                .where(Run.state.in_(["queued", "running"]))
                .with_for_update(skip_locked=True)
                .limit(20)
            )
        )
        for run in rows:
            advance(db, run.id)
        db.commit()
    # Core events are retained for inspection. No external event subscriber is enabled in this pilot.
    # Do not mark events sent without an acknowledged delivery; events remain pending by design.


def export_history(engine, settings):
    with Session(engine) as db:
        result = lake.export(db, BlobStore(settings), settings)
    if result["run_id"]:
        logger.info("lake_exported run=%s files=%d", result["run_id"], len(result["files"]))


def main():
    global stopping
    logging.basicConfig(level=logging.INFO)
    settings = Settings(service_name="core")
    engine = make_engine(settings.database_url)
    next_export = time.monotonic() + 30  # let the API finish starting before the first export

    def stop(*_):
        global stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    while not stopping:
        try:
            tick(engine)
        except Exception as exc:
            logger.error("reconcile_failed type=%s", type(exc).__name__)
        if settings.lake_export_seconds > 0 and time.monotonic() >= next_export:
            next_export = time.monotonic() + settings.lake_export_seconds
            try:
                export_history(engine, settings)
            except Exception as exc:  # the lake being down must not stop workflow runs
                logger.error("lake_export_failed type=%s", type(exc).__name__)
        time.sleep(2)


if __name__ == "__main__":
    main()
