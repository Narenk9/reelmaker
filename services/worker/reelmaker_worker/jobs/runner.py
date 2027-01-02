"""Runs queued jobs. `python -m reelmaker_worker.jobs.runner` keeps going, for local use."""

import logging
import os
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import psycopg

from reelmaker_worker.jobs.handlers.drive import import_drive
from reelmaker_worker.jobs.handlers.ingest import ingest
from reelmaker_worker.jobs.handlers.music import analyse_song
from reelmaker_worker.jobs.handlers.reel import make_reel
from reelmaker_worker.jobs.queue import Job, JobQueue
from reelmaker_worker.jobs.sweeper import sweep
from reelmaker_worker.storage import R2Storage, Storage

Handler = Callable[[dict[str, Any], psycopg.Connection[Any], Storage], None]
HANDLERS: dict[str, Handler] = {
    "drive": import_drive,
    "ingest": lambda payload, conn, storage: ingest(payload["media_id"], conn, storage),
    "music": lambda payload, conn, storage: analyse_song(payload["audio_key"], conn, storage),
    "reel": make_reel,
}
BEAT_S = 60.0  # Well below the sweeper's STALE_AFTER.
JOB_LIMIT_S = 60 * 60.0  # After this a job stops saying it is alive, so the sweeper takes it.

log = logging.getLogger(__name__)


def drain(conn: psycopg.Connection[Any], storage: Storage, worker_id: str) -> int:
    """Runs jobs until none is due. Returns how many it ran."""
    queue, count = JobQueue(conn), 0
    while job := queue.claim(worker_id):
        count += 1
        try:
            with _alive(queue, job):
                HANDLERS[job.type](job.payload, conn, storage)
        except Exception as error:
            log.exception("job %s (%s) failed", job.id, job.type)
            queue.fail(job, f"{type(error).__name__}: {error}")
        else:
            queue.succeed(job)
    return count


@contextmanager
def _alive(queue: JobQueue, job: Job) -> Iterator[None]:
    """Keeps the claim fresh while the job runs, because long videos take a while."""
    done = threading.Event()
    give_up_at = time.monotonic() + JOB_LIMIT_S

    def beat() -> None:
        while not done.wait(BEAT_S) and time.monotonic() < give_up_at:
            try:
                queue.beat(job)
            except psycopg.Error:
                log.warning("job %s could not say it is alive", job.id)

    thread = threading.Thread(target=beat, daemon=True)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()


def connect() -> psycopg.Connection[Any]:
    # Supabase's connection pooler doesn't support prepared statements.
    return psycopg.connect(
        os.environ["DATABASE_URL"],
        autocommit=True,
        prepare_threshold=None,
        # Without these, a connection that dies silently blocks the worker forever.
        connect_timeout=10,
        keepalives_idle=30,
        keepalives_interval=10,
        keepalives_count=3,
        tcp_user_timeout=60_000,
    )


def storage_from_env() -> R2Storage:
    names = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")
    return R2Storage(*(os.environ[name] for name in names))


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    storage, worker_id = storage_from_env(), f"local-{uuid4()}"
    while True:
        try:
            with connect() as conn:
                while True:
                    sweep(conn, datetime.now(UTC))
                    drain(conn, storage, worker_id)
                    time.sleep(2)
        except psycopg.OperationalError as error:
            # The sweeper brings back the job that was running.
            log.warning("lost the database, connecting again: %s", error)
            time.sleep(5)


if __name__ == "__main__":
    main()
