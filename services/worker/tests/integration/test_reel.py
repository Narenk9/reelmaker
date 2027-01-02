"""From a prepared trip and song to two videos: the queue, the database and ffmpeg together."""

import shutil
from pathlib import Path
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from psycopg.types.json import Jsonb

from reelmaker_worker.engine.framing import Look
from reelmaker_worker.jobs import runner
from reelmaker_worker.jobs.handlers import look, reel
from reelmaker_worker.media.tools import BadFile
from tests.integration.conftest import OWNER, PROJECT, Db, MemoryStorage, as_user
from tests.media.make import ffmpeg, photo, video

SONG = f"projects/{PROJECT}/audio/song"
ROOT = f"projects/{PROJECT}/"


@pytest.fixture(autouse=True)
def trip(db: Db, project: None, storage: MemoryStorage, tmp_path: Path) -> None:
    """Three photos, a clip, and a song with a beat every half second."""
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is not installed")
    for n in range(3):
        add(db, storage, photo(tmp_path / f"{n}.jpg", size=(300 + n, 400)))
    add(db, storage, video(tmp_path / "3.mp4", seconds=4))

    ffmpeg("-f", "lavfi", "-i", "sine=duration=80", tmp_path / "song.mp3")
    storage.files[SONG] = (tmp_path / "song.mp3").read_bytes()
    beats = [n / 2 for n in range(160)]
    hits = [
        {"time_s": t, "kind": "beat" if n % 4 else "downbeat", "strength": 1, "brightness": 1}
        for n, t in enumerate(beats)
    ]
    db.execute("delete from music_analyses where sha256 = 'song'")
    db.execute(
        "insert into music_analyses"
        "  (sha256, bpm, beats, downbeats, sections, energy, candidate_windows)"
        " values ('song', 120, %s, %s, '[]', %s, '[]')",
        (Jsonb(beats), Jsonb(beats[::4]), Jsonb(hits)),
    )
    db.execute(
        "insert into audio_sources"
        "  (project_id, kind, audio_key, sha256, status, window_start_s, window_end_s)"
        " values (%s, 'platform_sync', %s, 'song', 'analyzed', 10, 70)",
        (PROJECT, SONG),
    )


def add(db: Db, storage: MemoryStorage, path: Path) -> None:
    media, kind = uuid4(), "video" if path.suffix == ".mp4" else "photo"
    storage.files[f"{ROOT}proxies/{media}"] = path.read_bytes()
    db.execute(
        "insert into media_items"
        "  (id, project_id, source, kind, filename, sha256, duration_s, proxy_key, status)"
        " values (%s, %s, 'device', %s, %s, %s, %s, %s, 'ingested')",
        (
            *(media, PROJECT, kind, path.name, path.name),
            *(4 if kind == "video" else None, f"{ROOT}proxies/{media}"),
        ),
    )


def ask(db: Db) -> None:
    with as_user(db, OWNER):
        db.execute("select make_reel(%s)", (PROJECT,))


def one(db: Db, query: str) -> tuple[Any, ...]:
    row = db.execute(query).fetchone()  # pyright: ignore[reportArgumentType, reportCallIssue]
    assert row
    return row


def stored(storage: MemoryStorage, folder: str) -> list[str]:
    return sorted(key for key in storage.files if key.startswith(f"{ROOT}{folder}/"))


def test_a_trip_becomes_two_videos(db: Db, storage: MemoryStorage) -> None:
    ask(db)
    ask(db)
    assert one(db, "select count(*) from jobs") == (1,), "asking twice makes one reel"
    assert one(db, "select status from projects") == ("exporting",)
    assert runner.drain(db, storage, "w1") == 1
    assert one(db, "select status from projects") == ("done",)

    version, edl = one(
        db, "select v.id, v.edl from projects p join edit_versions v on v.id = current_version_id"
    )
    rows = db.execute("select variant, status, video_key, duration_s::float, bytes from renders")
    made = {row[0]: row[1:] for row in rows}
    assert set(made) == {"with_audio", "no_audio"}
    for variant, (status, key, duration, size) in made.items():
        assert (status, key) == ("done", f"{ROOT}renders/{version}/reel_{variant}.mp4")
        assert duration == edl["duration"]
        assert size == len(storage.files[key])
        assert storage.types[key] == "video/mp4"
    assert len(stored(storage, "segments")) == len(edl["slots"])
    assert one(db, "select progress from projects") == (90,)


def test_the_users_cuts_are_used_and_the_rest_is_reused(db: Db, storage: MemoryStorage) -> None:
    ask(db)
    runner.drain(db, storage, "w1")
    first = one(db, "select current_version_id from projects")
    before = set(stored(storage, "segments"))

    # The first cut stays, and a new one follows it.
    cut = one(db, "select (edl #>> '{slots,0,end}')::float from edit_versions")[0]
    db.execute("update audio_sources set user_cuts = %s", (Jsonb([10 + cut, 10.5 + cut]),))
    ask(db)
    runner.drain(db, storage, "w1")
    assert one(db, "select count(*) from edit_versions") == (2,)
    edl = one(db, "select edl from edit_versions where version_no = 2")[0]
    assert {cut, cut + 0.5} <= {slot["end"] for slot in edl["slots"]}
    added = set(stored(storage, "segments")) - before
    assert 0 < len(added) < len(edl["slots"])

    db.execute("update audio_sources set user_cuts = null")
    writes = storage.writes
    ask(db)
    assert runner.drain(db, storage, "w1") == 1
    assert one(db, "select status, current_version_id from projects") == ("done", *first)
    assert storage.writes == writes, "an earlier choice brings its videos back"


def test_a_worker_that_stops_halfway_leaves_no_second_copy(
    db: Db, storage: MemoryStorage, monkeypatch: pytest.MonkeyPatch
) -> None:
    def crash(*_: object) -> None:
        raise ConnectionError

    with monkeypatch.context() as patch:
        patch.setattr(reel, "add_song", crash)
        ask(db)
        runner.drain(db, storage, "w1")
    assert one(db, "select status from projects") == ("exporting",)
    writes = storage.writes
    db.execute("update jobs set run_after = now()")
    runner.drain(db, storage, "w2")
    assert one(db, "select status from projects") == ("done",)
    assert storage.writes == writes + 2, "the segments come from the cache"
    assert one(db, "select count(*) from edit_versions") == (1,)
    assert one(db, "select count(*) from renders") == (2,)


def test_a_reel_that_keeps_failing_says_so(db: Db, storage: MemoryStorage) -> None:
    storage.broken = True
    ask(db)
    for _ in range(5):
        db.execute("update jobs set run_after = now() where status = 'queued'")
        runner.drain(db, storage, "w1")
    assert one(db, "select status, error from projects") == ("failed", "gave_up")
    storage.broken = False
    ask(db)
    runner.drain(db, storage, "w1")
    assert one(db, "select status, error from projects") == ("done", None)


def test_only_the_last_reel_asked_for_counts(
    db: Db, storage: MemoryStorage, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The user changes their cuts while a reel is being made."""
    join = reel.join

    def change_meanwhile(*args: Any) -> None:
        join(*args)
        monkeypatch.setattr(reel, "join", join)
        db.execute("update audio_sources set user_cuts = '[12, 13]'")
        ask(db)

    monkeypatch.setattr(reel, "join", change_meanwhile)
    ask(db)
    queue = runner.JobQueue(db)
    job = queue.claim("w1")
    assert job
    reel.make_reel(job.payload, db, storage)
    queue.succeed(job)
    found = one(db, "select status, current_version_id, progress from projects")
    assert found == ("exporting", None, 0), "the new one starts from the beginning"
    runner.drain(db, storage, "w1")
    edl = one(
        db, "select v.edl from projects p join edit_versions v on v.id = p.current_version_id"
    )[0]
    assert one(db, "select status from projects") == ("done",)
    assert {2, 3} <= {slot["end"] for slot in edl["slots"]}


def test_a_failed_reel_leaves_the_earlier_one(
    db: Db, storage: MemoryStorage, monkeypatch: pytest.MonkeyPatch
) -> None:
    def bad(*_: object) -> None:
        raise BadFile("render_failed")

    ask(db)
    runner.drain(db, storage, "w1")
    first = one(db, "select current_version_id from projects")
    db.execute("update audio_sources set user_cuts = '[12, 13]'")
    monkeypatch.setattr(reel, "add_song", bad)
    ask(db)
    assert runner.drain(db, storage, "w1") == 1
    found = one(db, "select status, error, current_version_id from projects")
    assert found == ("failed", "render_failed", *first), "at once, without trying again"


def test_too_little_media_is_explained(db: Db, storage: MemoryStorage) -> None:
    db.execute("update media_items set status = 'skipped' where kind = 'photo'")
    db.execute("update media_items set duration_s = 0.2")
    ask(db)
    runner.drain(db, storage, "w1")
    assert one(db, "select status, error from projects") == ("failed", "too_little_media")


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ("update media_items set status = 'uploaded' where filename = '0.jpg'", "still_preparing"),
        ("update media_items set status = 'skipped'", "no_media"),
        ("update audio_sources set status = 'uploaded'", "no_song"),
    ],
)
def test_it_waits_until_everything_is_there(db: Db, change: str, reason: str) -> None:
    db.execute(change)  # pyright: ignore[reportArgumentType, reportCallIssue]
    with pytest.raises(psycopg.errors.RaiseException, match=reason):
        ask(db)


def test_a_file_left_out_is_gone_and_comes_back(db: Db, storage: MemoryStorage) -> None:
    def shown() -> tuple[Any, set[str]]:
        runner.drain(db, storage, "w1")
        version, edl = one(
            db,
            "select v.id, v.edl from projects p join edit_versions v on v.id = current_version_id",
        )
        return version, {slot["media_id"] for slot in edl["slots"]}

    ask(db)
    first, before = shown()
    gone = sorted(before)[0]
    with as_user(db, OWNER):
        db.execute("select leave_out(%s, true)", (gone,))
    ask(db)
    second, after = shown()
    assert second != first
    assert after == before - {gone}
    assert (
        set(
            one(
                db,
                "select payload -> 'keep' from jobs where status = 'succeeded'"
                " and payload -> 'keep' <> '[]'",
            )[0]
        )
        == after
    )

    with as_user(db, OWNER):
        db.execute("select leave_out(%s, false)", (gone,))
    ask(db)
    assert shown()[0] == first, "the same choice gives the same reel"


def test_changing_one_shot_makes_only_that_one_again(db: Db, storage: MemoryStorage) -> None:
    ask(db)
    runner.drain(db, storage, "w1")
    first, edl = one(
        db, "select v.id, v.edl from projects p join edit_versions v on v.id = current_version_id"
    )
    before = len(stored(storage, "segments"))
    clip = next(slot for slot in edl["slots"] if slot["src_out"])
    moved = {"op": "replace_slot", "slot": clip["id"], "media_id": clip["media_id"], "src_in": 0}

    def change(version: Any, op: dict[str, Any]) -> None:
        with as_user(db, OWNER):
            db.execute("select edit_reel(%s, %s, %s)", (PROJECT, version, Jsonb([op])))
        runner.drain(db, storage, "w1")

    change(first, moved)
    assert one(db, "select status from projects") == ("done",)
    version, parent, by, ops, new = one(
        db,
        "select v.id, parent_id, created_by, ops, v.edl from projects p"
        " join edit_versions v on v.id = current_version_id",
    )
    assert (parent, by, ops) == (first, "user", [moved])
    changed = [a["id"] for a, b in zip(edl["slots"], new["slots"], strict=True) if a != b]
    assert changed == [clip["id"]]
    assert len(stored(storage, "segments")) == before + 1

    change(version, {**moved, "slot": "gone"})
    found = one(db, "select status, error, current_version_id from projects")
    assert found == ("failed", "bad_edit", version), "the reel stays as it was"


def test_a_file_is_put_into_the_reel(db: Db, storage: MemoryStorage) -> None:
    ask(db)
    runner.drain(db, storage, "w1")
    query = "select v.id, v.edl from projects p join edit_versions v on v.id = current_version_id"
    version, edl = one(db, query)
    first = edl["slots"][0]
    photo = next(s["media_id"] for s in edl["slots"][1:] if not s["src_out"])
    op = {"op": "insert_slot", "slot": "n1", "media_id": photo, "src_in": 0, "before": first["id"]}
    with as_user(db, OWNER):
        db.execute("select edit_reel(%s, %s, %s)", (PROJECT, version, Jsonb([op])))
    runner.drain(db, storage, "w1")
    assert one(db, "select status, error from projects") == ("done", None)
    new = one(db, query)[1]
    assert [slot["media_id"] for slot in new["slots"][:2]] == [photo, first["media_id"]]
    assert new["duration"] >= edl["duration"]


def test_the_reel_follows_the_order_of_the_files(db: Db, storage: MemoryStorage) -> None:
    ids = [
        str(id) for (id,) in db.execute("select id from file_order(%s) order by place", (PROJECT,))
    ]
    with as_user(db, OWNER):
        db.execute("select place_file(%s, %s)", (ids[-1], ids[0]))
    ask(db)
    runner.drain(db, storage, "w1")
    edl = one(db, "select v.edl from projects p join edit_versions v on v.id = current_version_id")[
        0
    ]
    shown = list(dict.fromkeys(slot["media_id"] for slot in edl["slots"]))
    order = [ids[-1], *ids[:-1]]
    assert shown == [id for id in order if id in shown]
    assert shown[0] == ids[-1]


def test_a_trimmed_video_shows_only_that_part(db: Db, storage: MemoryStorage) -> None:
    (video,) = one(db, "select id from media_items where kind = 'video' order by id limit 1")
    with as_user(db, OWNER):
        db.execute("select trim_video(%s, 2.5, 4)", (video,))
    ask(db)
    runner.drain(db, storage, "w1")
    edl = one(db, "select v.edl from projects p join edit_versions v on v.id = current_version_id")[
        0
    ]
    shots = [slot for slot in edl["slots"] if slot["media_id"] == str(video)]
    assert shots
    assert all(slot["src_in"] >= 2.5 and slot["src_out"] <= 4 for slot in shots)


def test_faces_stay_in_the_frame(
    db: Db, storage: MemoryStorage, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    add(db, storage, photo(tmp_path / "wide.jpg", size=(1600, 900)))
    db.execute("update media_items set width = 300, height = 400")
    db.execute("update media_items set width = 1600, height = 900 where filename = 'wide.jpg'")
    looked: list[int] = []

    def find(_: Path, kind: str, width: int, height: int) -> list[Look]:
        looked.append(width)
        return [Look(0, [[0.15, 0.3, 0.1, 0.2]])] if width == 1600 else []

    monkeypatch.setattr(look, "find_faces", find)
    ask(db)
    runner.drain(db, storage, "w1")
    edl = one(db, "select edl from edit_versions")[0]
    wide = str(one(db, "select id from media_items where filename = 'wide.jpg'")[0])
    crops = {slot["media_id"]: slot["crop"] for slot in edl["slots"]}
    assert crops.pop(wide) == {"start": 0.2, "end": 0.2}
    assert set(map(str, crops.values())) == {"None"}
    saved = one(db, "select local -> 'focus' from media_analyses a join media_items m"
        " using (project_id, sha256) where m.filename = 'wide.jpg'")  # fmt: skip
    assert saved == ([[0, 0.2]],)

    before = len(looked)
    db.execute("update audio_sources set user_cuts = %s", (Jsonb([11, 12.5]),))
    ask(db)
    runner.drain(db, storage, "w1")
    assert len(looked) == before, "it looks at each file only once"


def test_the_project_knows_what_its_reel_was_made_from(db: Db, storage: MemoryStorage) -> None:
    ask(db)
    assert one(db, "select made_from from projects") == (None,), "only once it is there"
    runner.drain(db, storage, "w1")
    made, version, edl = one(
        db,
        "select made_from, v.id, v.edl from projects p"
        " join edit_versions v on v.id = current_version_id",
    )
    order = db.execute("select id from file_order(%s) order by place", (PROJECT,)).fetchall()
    assert made["files"] == [str(id) for (id,) in order]
    assert (made["song"]["start_s"], made["song"]["cuts"], made["parts"]) == (10, None, {})

    clip = next(slot for slot in edl["slots"] if slot["src_out"])
    op = {"op": "replace_slot", "slot": clip["id"], "media_id": clip["media_id"], "src_in": 0}
    with as_user(db, OWNER):
        db.execute("select edit_reel(%s, %s, %s)", (PROJECT, version, Jsonb([op])))
    runner.drain(db, storage, "w1")
    assert one(db, "select status, made_from from projects") == ("done", made)
