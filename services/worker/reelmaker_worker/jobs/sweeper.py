"""Rescues jobs whose worker stopped without an answer. Runs every 5 minutes."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from psycopg import Connection

# Must be longer than any job is allowed to run, or a working job is handed out twice.
STALE_AFTER = timedelta(minutes=15)


@dataclass(frozen=True)
class SweepResult:
    requeued: int
    dead: int


def sweep(conn: Connection[Any], now: datetime) -> SweepResult:
    """Queues stuck jobs again. Those with no attempts left end as dead."""
    statuses = conn.execute(
        """
        update jobs set locked_by = null, locked_at = null,
          error = 'The worker stopped without an answer',
          status = case when attempts < max_attempts then 'queued' else 'dead' end,
          finished_at = case when attempts < max_attempts then null else %(now)s end
        where status = 'running' and locked_at < %(stale)s
        returning status
        """,
        {"now": now, "stale": now - STALE_AFTER},
    ).fetchall()
    dead = statuses.count(("dead",))
    return SweepResult(requeued=len(statuses) - dead, dead=dead)
