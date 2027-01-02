"""Uploaded file in, working copy out: the queue, the database and ffmpeg together."""

import shutil
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest

from reelmaker_worker.jobs import runner
from reelmaker_worker.jobs.handlers.ingest import ingest
from reelmaker_worker.jobs.queue import JobQueue
from reelmaker_worker.jobs.sweeper import STALE_AFTER, SweepResult, sweep
from reelmaker_worker.media.prepare import Prepared
from reelmaker_worker.media.tools import BadFile
from reelmaker_worker.storage import Storage
from tests.integration.conftest import OWNER, PROJECT, Db, MemoryStorage, as_user
from tests.media.make import MARKERS, jpeg_size, photo, video


@pytest.fixture(autouse=True)
def ready(project: None) -> None:
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed")


def upload(db: Db, storage: MemoryStorage, path: Path) -> UUID:
    """As the browser does: the file is stored, then the user says it is finished."""
    media = uuid4()
    key = f"projects/{PROJECT}/originals/{media}"
    db.execute(
        "insert into media_items (id, project_id, source, kind, filename, bytes, original_key)"
        " values (%s, %s, 'device', 'photo', %s, 1, %s)",
        (media, PROJECT, path.name, key),
    )
    storage.files[key] = path.read_bytes()
    with as_user(db, OWNER):
        db.execute("select finish_upload(%s)", (media,))
    return media


def item(db: Db, media: UUID, columns: str) -> tuple[Any, ...]:
    found = db.execute(f"select {columns} from media_items where id = %s", (media,)).fetchone()  # pyright: ignore[reportArgumentType, reportCallIssue]
    assert found
    return found


def make_due(db: Db) -> None:
    db.execute("update jobs set run_after = now() where status = 'queued'")


def test_an_upload_is_prepared(db: Db, storage: MemoryStorage, tmp_path: Path) -> None:
    clip = upload(db, storage, video(tmp_path / "a.mov"))
    shot = upload(db, storage, photo(tmp_path / "a.jpg"))
    assert runner.drain(db, storage, "w1") == 2

    columns = "status, kind, width, height, hdr, error, proxy_key, thumb_key"
    root = f"projects/{PROJECT}"
    assert item(db, clip, columns) == (
        *("ingested", "video", 320, 180, False, None),
        f"{root}/proxies/{clip}.mp4",
        f"{root}/thumbs/{clip}.jpg",
    )
    assert item(db, shot, columns) == (
        *("ingested", "photo", 400, 300, False, None),
        f"{root}/proxies/{shot}.jpg",
        f"{root}/thumbs/{shot}.jpg",
    )
    sha, captured = item(db, shot, "sha256, captured_at")
    assert len(sha) == 64
    assert captured == datetime(2026, 12, 20, 13, 0, tzinfo=UTC)

    assert jpeg_size(storage.files[f"{root}/thumbs/{shot}.jpg"]) == (400, 300)
    assert storage.types[f"{root}/proxies/{clip}.mp4"] == "video/mp4"
    assert storage.types[f"{root}/proxies/{shot}.jpg"] == "image/jpeg"
    made = [data for key, data in storage.files.items() if "/originals/" not in key]
    assert len(made) == 4
    assert not any(marker in data for data in made for marker in MARKERS)


def test_a_second_run_changes_nothing(db: Db, storage: MemoryStorage, tmp_path: Path) -> None:
    shot = upload(db, storage, photo(tmp_path / "a.jpg"))
    runner.drain(db, storage, "w1")
    before = item(db, shot, "media_items::text")
    db.execute("update jobs set status = 'queued'")
    assert runner.drain(db, storage, "w1") == 1
    assert item(db, shot, "media_items::text") == before
    assert storage.writes == 2


def test_bad_files_and_copies_are_skipped(db: Db, storage: MemoryStorage, tmp_path: Path) -> None:
    (tmp_path / "text.jpg").write_text("just some text")
    bad = upload(db, storage, tmp_path / "text.jpg")
    first = upload(db, storage, photo(tmp_path / "a.jpg"))
    copy = upload(db, storage, tmp_path / "a.jpg")
    runner.drain(db, storage, "w1")
    assert item(db, bad, "status, error") == ("skipped", "not_media")
    assert item(db, first, "status") == ("ingested",)
    assert item(db, copy, "status, error, proxy_key") == ("skipped", "duplicate", None)
    assert db.execute("select distinct status from jobs").fetchall() == [("succeeded",)]


def test_a_file_that_failed_does_not_block_its_copy(
    db: Db, storage: MemoryStorage, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = upload(db, storage, photo(tmp_path / "a.jpg"))
    db.execute("update jobs set max_attempts = 1")
    with monkeypatch.context() as broken:
        broken.setattr(storage, "upload", lambda *_: 1 / 0)
        runner.drain(db, storage, "w1")
    assert item(db, first, "status, error") == ("failed", "gave_up")
    copy = upload(db, storage, tmp_path / "a.jpg")
    (tmp_path / "text.jpg").write_text("just some text")
    broken_files = [upload(db, storage, tmp_path / "text.jpg") for _ in range(2)]
    runner.drain(db, storage, "w1")
    assert item(db, copy, "status") == ("ingested",)
    assert [item(db, bad, "error") for bad in broken_files] == [("not_media",)] * 2


def test_a_late_worker_cannot_undo_a_finished_file(
    db: Db, storage: MemoryStorage, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shot = upload(db, storage, photo(tmp_path / "a.jpg"))

    def overtaken(source: Path, folder: Path) -> Prepared:
        monkeypatch.undo()
        ingest(str(shot), db, storage)  # Another worker finishes the file first.
        raise BadFile("too_slow")

    monkeypatch.setattr("reelmaker_worker.jobs.handlers.ingest.prepare", overtaken)
    runner.drain(db, storage, "w1")
    assert item(db, shot, "status, error, sha256 is not null") == ("ingested", None, True)


def test_a_file_survives_storage_being_down(db: Db, storage: MemoryStorage, tmp_path: Path) -> None:
    shot = upload(db, storage, photo(tmp_path / "a.jpg"))
    storage.broken = True
    runner.drain(db, storage, "w1")
    assert item(db, shot, "status") == ("uploaded",)
    assert db.execute("select status, error from jobs").fetchone() == (
        "queued",
        "ConnectionError: storage is down",
    )
    storage.broken = False
    make_due(db)
    runner.drain(db, storage, "w1")
    assert item(db, shot, "status") == ("ingested",)


def test_a_file_whose_job_gives_up_is_failed_and_can_be_tried_again(
    db: Db, storage: MemoryStorage, tmp_path: Path
) -> None:
    shot = upload(db, storage, photo(tmp_path / "a.jpg"))
    storage.broken = True
    for _ in range(5):
        make_due(db)
        runner.drain(db, storage, "w1")
    assert item(db, shot, "status, error") == ("failed", "gave_up")
    storage.broken = False
    db.execute("update jobs set status = 'queued', attempts = 0")
    make_due(db)
    runner.drain(db, storage, "w1")
    assert item(db, shot, "status, error") == ("ingested", None)


def test_a_file_that_kills_every_worker_is_failed(
    db: Db, storage: MemoryStorage, tmp_path: Path
) -> None:
    shot = upload(db, storage, photo(tmp_path / "a.jpg"))
    db.execute("update jobs set attempts = 4")
    job = JobQueue(db).claim("w1")
    assert job
    later = datetime.now(UTC) + STALE_AFTER + timedelta(minutes=1)
    assert sweep(db, later) == SweepResult(requeued=0, dead=(job.id,))
    assert item(db, shot, "status, error") == ("failed", "gave_up")


def test_a_slow_job_keeps_its_claim(db: Db, storage: MemoryStorage, monkeypatch: Any) -> None:
    seen: list[bool] = []

    def slow(payload: dict[str, Any], conn: Db, store: Storage) -> None:
        db.execute("update jobs set locked_at = now() - interval '1 hour'")
        for _ in range(50):
            threading.Event().wait(0.1)
            if sweep_finds_nothing():
                seen.append(True)
                return

    def sweep_finds_nothing() -> bool:
        row = db.execute("select locked_at > now() - interval '1 minute' from jobs").fetchone()
        return row == (True,)

    monkeypatch.setitem(runner.HANDLERS, "slow", slow)
    monkeypatch.setattr(runner, "BEAT_S", 0.1)
    db.execute(
        "insert into jobs (type, max_attempts, idempotency_key) values ('slow', 1, 'slow-test')"
    )
    runner.drain(db, storage, "w1")
    assert seen == [True]
    assert db.execute("select status from jobs").fetchone() == ("succeeded",)


def test_a_file_deleted_meanwhile_is_ignored(
    db: Db, storage: MemoryStorage, tmp_path: Path
) -> None:
    shot = upload(db, storage, photo(tmp_path / "a.jpg"))
    db.execute("delete from media_items where id = %s", (shot,))
    runner.drain(db, storage, "w1")
    assert db.execute("select status from jobs").fetchone() == ("succeeded",)
    assert storage.writes == 0


def test_a_project_never_holds_more_than_its_limit(
    db: Db, storage: MemoryStorage, tmp_path: Path
) -> None:
    shot = upload(db, storage, photo(tmp_path / "a.jpg"))
    db.execute(
        "insert into media_items (project_id, source, kind, filename, bytes, status)"
        " values (%s, 'photos', 'video', 'big.mp4', %s, 'ingested')",
        (PROJECT, 4 * 1024**3),
    )
    runner.drain(db, storage, "w1")
    assert item(db, shot, "status, error") == ("skipped", "too_big")


def test_the_time_from_google_is_kept(db: Db, storage: MemoryStorage, tmp_path: Path) -> None:
    clip = upload(db, storage, video(tmp_path / "a.mov"))
    taken = datetime(2026, 12, 24, 10, tzinfo=UTC)
    db.execute("update media_items set captured_at = %s where id = %s", (taken, clip))
    runner.drain(db, storage, "w1")
    (found,) = item(db, clip, "captured_at")
    assert found is not None
