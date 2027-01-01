"""A real local Postgres. `make check-db` provides it; elsewhere these tests are skipped."""

import os
from collections.abc import Iterator
from typing import Any

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

URL = os.environ.get("TEST_DATABASE_URL")
LOCAL_HOSTS = {"127.0.0.1", "localhost", "supabase_db_reelmaker"}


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
