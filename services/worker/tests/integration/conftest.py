"""A real local Postgres. `make check-db` provides it; elsewhere these tests are skipped."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from uuid import UUID

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

URL = os.environ.get("TEST_DATABASE_URL")
LOCAL_HOSTS = {"127.0.0.1", "localhost", "supabase_db_reelmaker"}
OWNER = UUID("00000000-0000-0000-0000-0000000000f1")
PROJECT = UUID("10000000-0000-0000-0000-0000000000f1")
Db = psycopg.Connection[Any]


def connect() -> psycopg.Connection[Any]:
    assert URL
    assert conninfo_to_dict(URL).get("host") in LOCAL_HOSTS, "only for a local test database"
    return psycopg.connect(URL, autocommit=True)


@pytest.fixture
def db() -> Iterator[psycopg.Connection[Any]]:
    if not URL:
        pytest.skip("TEST_DATABASE_URL is not set")
    with connect() as conn:
        left = conn.execute("select count(*) from jobs").fetchone()
        assert left == (0,), "the test database already has jobs: run `supabase db reset`"
        yield conn
        conn.execute("delete from jobs")


class MemoryStorage:
    """Keeps files in memory, and counts how often each one is written."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.types: dict[str, str] = {}
        self.writes = 0
        self.broken = False

    def download(self, key: str, path: Path) -> None:
        if self.broken:
            raise ConnectionError("storage is down")
        path.write_bytes(self.files[key])

    def upload(self, path: Path, key: str, content_type: str) -> None:
        self.files[key] = path.read_bytes()
        self.types[key] = content_type
        self.writes += 1


@pytest.fixture
def storage() -> MemoryStorage:
    return MemoryStorage()


@pytest.fixture
def project(db: Db) -> Iterator[None]:
    db.execute("insert into allowlist (email) values ('ingest@example.test')")
    db.execute(
        "insert into auth.users (id, email, email_confirmed_at)"
        " values (%s, 'ingest@example.test', now())",
        (OWNER,),
    )
    db.execute("insert into projects (id, owner_id, title) values (%s, %s, 'T')", (PROJECT, OWNER))
    yield
    db.execute("delete from projects where id = %s", (PROJECT,))
    db.execute("delete from auth.users where id = %s", (OWNER,))
    db.execute("delete from allowlist where email = 'ingest@example.test'")


@contextmanager
def as_user(db: Db, user: UUID) -> Iterator[None]:
    """Acts as a signed-in user, under the access rules, and commits at the end."""
    with db.transaction():
        db.execute("set local role authenticated")
        db.execute(
            "select set_config('request.jwt.claims', %s, true)",
            (f'{{"sub":"{user}","role":"authenticated"}}',),
        )
        yield
