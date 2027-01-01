"""Rescues jobs whose worker stopped without an answer. Runs every 5 minutes."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from psycopg import Connection

from reelmaker_worker.jobs.queue import FIRST_RETRY_AFTER

# Must be longer than any job is allowed to run, or a working job is handed out twice.
STALE_AFTER = timedelta(minutes=15)


@dataclass(frozen=True)
class SweepResult:
    requeued: int
    dead: tuple[UUID, ...]  # Their handlers were killed, so nobody has reported these yet.


def sweep(conn: Connection[Any], now: datetime) -> SweepResult:
    """Queues stuck jobs again, after a wait. Those with no attempts left end as dead."""
    rows = conn.execute(
        """
        update jobs set locked_by = null, locked_at = null,
          error = 'The worker stopped without an answer',
          status = case when attempts < max_attempts then 'queued' else 'dead' end,
          run_after = %(now)s + %(wait)s * power(2, attempts - 1),
          finished_at = case when attempts < max_attempts then null else %(now)s end
        where status = 'running' and locked_at < %(stale)s
        returning id, status
        """,
        {"now": now, "stale": now - STALE_AFTER, "wait": FIRST_RETRY_AFTER},
    ).fetchall()
    dead = tuple(job_id for job_id, status in rows if status == "dead")
    return SweepResult(requeued=len(rows) - len(dead), dead=dead)
