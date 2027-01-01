"""The `jobs` table as a queue. Delivery is at least once, so handlers must be idempotent."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from uuid import UUID

from psycopg import Connection
from psycopg.rows import class_row

FIRST_RETRY_AFTER = timedelta(seconds=30)  # Doubles with every further failure.
MAX_ERROR_CHARS = 2000


@dataclass(frozen=True)
class Job:
    """One claim of a job. `worker_id` and `attempt` prove the claim is still ours."""

    id: UUID
    project_id: UUID | None
    type: str
    payload: dict[str, Any]
    worker_id: str
    attempt: int


class JobQueue:
    """Needs an autocommit connection, so that a claim is visible to others at once."""

    def __init__(self, conn: Connection[Any]) -> None:
        self._conn = conn

    def claim(self, worker_id: str) -> Job | None:
        """Takes the job that has been due the longest, or None if nothing is due."""
        with self._conn.cursor(row_factory=class_row(Job)) as cursor:
            return cursor.execute(
                """
                update jobs set status = 'running', attempts = attempts + 1, locked_by = %s,
                  locked_at = now(), started_at = coalesce(started_at, now())
                where id = (
                  select id from jobs where status = 'queued' and run_after <= now()
                  order by run_after limit 1 for update skip locked)
                returning id, project_id, type, payload, locked_by as worker_id,
                  attempts as attempt
                """,
                (worker_id,),
            ).fetchone()

    def beat(self, job: Job) -> bool:
        """Says the job is still being worked on. False as in `succeed`."""
        done = self._conn.execute(
            """
            update jobs set locked_at = now()
            where id = %s and status = 'running' and locked_by = %s and attempts = %s
            """,
            (job.id, job.worker_id, job.attempt),
        )
        return done.rowcount == 1

    def succeed(self, job: Job) -> bool:
        """False if the job is no longer ours: it was given to another worker, or deleted."""
        done = self._conn.execute(
            """
            update jobs set status = 'succeeded', locked_by = null, locked_at = null,
              error = null, finished_at = now()
            where id = %s and status = 'running' and locked_by = %s and attempts = %s
            """,
            (job.id, job.worker_id, job.attempt),
        )
        return done.rowcount == 1

    def fail(self, job: Job, error: str) -> bool:
        """Queues the job again after a wait, or ends it as dead. False as in `succeed`."""
        done = self._conn.execute(
            """
            update jobs set locked_by = null, locked_at = null, error = %s,
              status = case when attempts < max_attempts then 'queued' else 'dead' end,
              run_after = now() + %s * power(2, attempts - 1),
              finished_at = case when attempts < max_attempts then null else now() end
            where id = %s and status = 'running' and locked_by = %s and attempts = %s
            """,
            (
                # Postgres text can't hold NUL or the half characters in undecodable file names.
                error.replace("\x00", "").encode(errors="replace").decode()[:MAX_ERROR_CHARS],
                FIRST_RETRY_AFTER,
                job.id,
                job.worker_id,
                job.attempt,
            ),
        )
        return done.rowcount == 1
