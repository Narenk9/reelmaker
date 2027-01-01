"""The queue against a real Postgres. `make check-db` runs these; elsewhere they are skipped."""

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

from reelmaker_worker.jobs.queue import FIRST_RETRY_AFTER, Job, JobQueue
from reelmaker_worker.jobs.sweeper import STALE_AFTER, SweepResult, sweep

URL = os.environ.get("TEST_DATABASE_URL")
LOCAL_HOSTS = {"127.0.0.1", "localhost", "supabase_db_reelmaker"}

pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")


def connect() -> psycopg.Connection[Any]:
    assert URL
    assert conninfo_to_dict(URL).get("host") in LOCAL_HOSTS, "only for a local test database"
    return psycopg.connect(URL, autocommit=True)


@pytest.fixture
def db() -> Iterator[psycopg.Connection[Any]]:
    with connect() as conn:
        left = conn.execute("select count(*) from jobs").fetchone()
        assert left == (0,), "the test database already has jobs: run `supabase db reset`"
        yield conn
        conn.execute("delete from jobs")


def add(db: psycopg.Connection[Any], *, max_attempts: int = 3) -> UUID:
    job_id = uuid4()
    db.execute(
        "insert into jobs (id, type, payload, max_attempts, idempotency_key)"
        " values (%s, 'ingest', '{\"media_id\": \"m1\"}', %s, %s)",
        (job_id, max_attempts, str(job_id)),
    )
    return job_id


def row(db: psycopg.Connection[Any], job_id: UUID, columns: str) -> tuple[Any, ...]:
    found = db.execute(f"select {columns} from jobs where id = %s", (job_id,)).fetchone()  # pyright: ignore[reportArgumentType, reportCallIssue]
    assert found
    return found


def claim(db: psycopg.Connection[Any], worker: str = "w1") -> Job:
    job = JobQueue(db).claim(worker)
    assert job
    return job


def make_due(db: psycopg.Connection[Any]) -> None:
    db.execute("update jobs set run_after = now() where status = 'queued'")


def test_an_empty_queue_gives_nothing(db: psycopg.Connection[Any]) -> None:
    assert JobQueue(db).claim("w1") is None


def test_a_claimed_job_carries_its_work_and_can_succeed(db: psycopg.Connection[Any]) -> None:
    job_id = add(db)
    job = claim(db)
    assert (job.id, job.type, job.payload, job.attempt) == (job_id, "ingest", {"media_id": "m1"}, 1)
    assert row(db, job_id, "status, locked_by, started_at is not null") == ("running", "w1", True)
    assert JobQueue(db).succeed(job)
    assert row(db, job_id, "status, locked_by, finished_at is not null") == (
        "succeeded",
        None,
        True,
    )
    assert JobQueue(db).claim("w1") is None


def test_many_workers_at_once_never_share_a_job(db: psycopg.Connection[Any]) -> None:
    ids = {add(db) for _ in range(60)}

    def drain(number: int) -> list[UUID]:
        taken: list[UUID] = []
        with connect() as conn:
            while job := JobQueue(conn).claim(f"w{number}"):
                taken.append(job.id)
        return taken

    with ThreadPoolExecutor(8) as pool:
        taken = [job_id for result in pool.map(drain, range(8)) for job_id in result]
    assert len(taken) == 60
    assert set(taken) == ids


def test_a_job_being_claimed_does_not_block_the_next_worker(db: psycopg.Connection[Any]) -> None:
    add(db)
    add(db)
    with connect() as other, other.transaction():
        first = claim(other)
        db.execute("set statement_timeout = '2s'")
        assert claim(db, "w2").id != first.id


def test_failures_wait_longer_each_time_and_end_as_dead(db: psycopg.Connection[Any]) -> None:
    job_id = add(db, max_attempts=3)
    waits: list[float] = []
    for _ in range(2):
        assert JobQueue(db).fail(claim(db), "storage is down")
        assert JobQueue(db).claim("w1") is None, "not before its wait is over"
        status, wait = row(db, job_id, "status, extract(epoch from run_after - now())::float")
        assert status == "queued"
        waits.append(wait)
        make_due(db)
    assert waits == pytest.approx([30, 60], abs=5)

    assert JobQueue(db).fail(claim(db), "storage is down")
    assert row(db, job_id, "status, attempts, error, locked_by") == (
        "dead",
        3,
        "storage is down",
        None,
    )
    make_due(db)
    assert JobQueue(db).claim("w1") is None
    assert db.execute("select id from dead_letters").fetchall() == [(job_id,)]


def test_any_error_text_can_be_stored(db: psycopg.Connection[Any]) -> None:
    job_id = add(db)
    assert JobQueue(db).fail(claim(db), "bad\x00byte \udcff" + "x" * 100_000)
    (error,) = row(db, job_id, "error")
    assert error.startswith("badbyte")
    assert len(error) < 5000


def test_sweep_returns_stuck_jobs_and_leaves_working_ones(db: psycopg.Connection[Any]) -> None:
    job_id = add(db)
    claim(db)
    now = datetime.now(UTC)
    assert sweep(db, now) == SweepResult(requeued=0, dead=())
    later = now + STALE_AFTER + timedelta(minutes=1)
    assert sweep(db, later) == SweepResult(requeued=1, dead=())
    assert row(db, job_id, "status, locked_by, run_after") == (
        "queued",
        None,
        later + FIRST_RETRY_AFTER,
    ), "it waits, so a job that kills workers does not go first again"
    make_due(db)
    assert claim(db, "w2").attempt == 2


def test_a_job_that_always_kills_its_worker_ends_as_dead(db: psycopg.Connection[Any]) -> None:
    job_id = add(db, max_attempts=1)
    claim(db)
    later = datetime.now(UTC) + STALE_AFTER + timedelta(minutes=1)
    assert sweep(db, later) == SweepResult(requeued=0, dead=(job_id,))
    status, error, finished = row(db, job_id, "status, error, finished_at is not null")
    assert (status, finished) == ("dead", True)
    assert error


@pytest.mark.parametrize("second_worker", ["w1", "w2"])
def test_a_worker_that_lost_its_job_cannot_change_it(
    db: psycopg.Connection[Any], second_worker: str
) -> None:
    job_id = add(db)
    lost = claim(db, "w1")
    sweep(db, datetime.now(UTC) + STALE_AFTER + timedelta(minutes=1))
    make_due(db)
    current = claim(db, second_worker)
    assert not JobQueue(db).succeed(lost)
    assert not JobQueue(db).fail(lost, "too late")
    assert row(db, job_id, "status, error is null or error <> 'too late'") == ("running", True)
    assert JobQueue(db).succeed(current)
