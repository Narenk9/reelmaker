"""Cuts the reel and makes its two videos (ADR-0030). Safe to run twice."""

import hashlib
import json
import logging
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb

from reelmaker_worker.domain.edit_ops import EditOps
from reelmaker_worker.domain.edl import EDL, FPS, Moment, Slot
from reelmaker_worker.domain.music import MusicAnalysis, Window
from reelmaker_worker.engine.edit import BadEdit, apply_edits
from reelmaker_worker.engine.framing import place_crop
from reelmaker_worker.engine.simple_cut import TooLittleMedia, simple_cut
from reelmaker_worker.jobs.handlers.look import looks_at
from reelmaker_worker.media.render import VERSION, add_song, join, render_segment
from reelmaker_worker.media.tools import BadFile
from reelmaker_worker.storage import Storage

SOLVER_VERSION = "simple-cut-1"
EDIT_VERSION = "edit-1"
log = logging.getLogger(__name__)

AT_ONCE = 4  # Files. Each ffmpeg uses several cores itself.


def make_reel(payload: dict[str, Any], conn: Connection[Any], storage: Storage) -> None:
    project_id, reel = payload["project_id"], payload["reel"]
    wanted = conn.execute(
        "select 1 from projects where id = %s and wanted_reel = %s", (project_id, reel)
    ).fetchone()
    if not wanted:
        return  # Another one was asked for since.
    try:
        ops = payload.get("ops")
        edl = _edit(payload, conn) if ops else _cut(payload, conn)
        edl = _frame(project_id, edl, conn, storage)
        version = _save(project_id, edl, ops, conn)
        ready = conn.execute(
            "select count(*) from renders where edit_version_id = %s and status = 'done'",
            (version,),
        ).fetchone()
        if ready != (2,):
            _render(project_id, reel, version, edl, conn, storage)
    except (TooLittleMedia, BadEdit, BadFile) as error:  # Trying again won't help.
        log.warning("reel for project %s can't be made: %r", project_id, error)
        codes = {TooLittleMedia: "too_little_media", BadEdit: "bad_edit"}
        reason = codes.get(type(error)) or str(error)
        conn.execute(
            "update projects set status = 'failed', error = %s where id = %s and wanted_reel = %s",
            (reason, project_id, reel),
        )
        return
    choices = {name: payload.get(name) or {} for name in ("song", "files", "parts")}
    # Only now, so that an earlier reel stays until this one can be watched.
    conn.execute(
        "update projects set status = 'done', error = null, current_version_id = %s,"
        " reel_files = %s, made_from = coalesce(%s, made_from),"
        " reels_expire_at = now() + interval '90 days'"
        " where id = %s and wanted_reel = %s",
        (version, Jsonb(payload["files"]), None if ops else Jsonb(choices), project_id, reel),
    )


def _cut(payload: dict[str, Any], conn: Connection[Any]) -> EDL:
    """From what was chosen when the reel was asked for."""
    song = payload["song"]
    found = conn.execute(
        "select bpm::float, beats, downbeats, sections, energy, candidate_windows"
        " from music_analyses where sha256 = %s",
        (song["sha256"],),
    ).fetchone()
    if not found:
        raise LookupError("the song was deleted")
    bpm, beats, downbeats, sections, hits, windows = found
    music = MusicAnalysis(
        bpm=bpm, beats=beats, downbeats=downbeats, sections=sections, hits=hits, windows=windows
    )
    files = conn.execute(
        "select m.id, m.kind, coalesce(m.duration_s, 0)::float from media_items m"
        " join unnest(%s::uuid[]) with ordinality as f (id, place) on f.id = m.id"
        " where m.project_id = %s order by f.place",
        (payload["files"], payload["project_id"]),
    ).fetchall()
    parts = payload.get("parts") or {}  # Of videos that the user trimmed.
    moments: list[Moment] = []
    for id, kind, length in files:
        start, end = parts.get(str(id), (0, length))
        moments.append(Moment(media_id=str(id), kind=kind, src_in=start, src_out=end))
    window = Window(start_s=song["start_s"], end_s=song["end_s"])
    keep = set(payload.get("keep") or ())
    return simple_cut(moments, music, window, song["audio_key"], song["cuts"] or (), keep)


def _edit(payload: dict[str, Any], conn: Connection[Any]) -> EDL:
    """The version the user looked at, with their changes."""
    found = conn.execute(
        "select v.edl, a.energy from edit_versions v, music_analyses a"
        " where v.id = %s and v.project_id = %s and a.sha256 = %s",
        (payload["version"], payload["project_id"], payload["song"]["sha256"]),
    ).fetchone()
    if not found:
        raise LookupError("the reel or its song was deleted")
    edl, hits = found
    files = conn.execute(
        "select id, duration_s::float from media_items"
        " where project_id = %s and status = 'ingested'",
        (payload["project_id"],),
    ).fetchall()
    return apply_edits(
        EDL.model_validate(edl),
        EditOps.model_validate(payload["ops"]),
        {str(id): length for id, length in files},
        [hit["time_s"] for hit in hits],
        [hit["time_s"] for hit in hits if hit["kind"] == "downbeat"],
    )


def _frame(project_id: str, edl: EDL, conn: Connection[Any], storage: Storage) -> EDL:
    """Keeps faces in sight. Looks for them in files where nobody has yet."""
    used = list({slot.media_id for slot in edl.slots})
    files = conn.execute(
        "select id, width, height from media_items where project_id = %s and id = any(%s::uuid[])",
        (project_id, used),
    ).fetchall()
    sizes = {str(id): (width, height) for id, width, height in files if width and height}
    looks = looks_at(project_id, list(sizes), conn, storage)
    return edl.model_copy(
        update={
            "slots": [
                slot.model_copy(
                    update={
                        "crop": place_crop(
                            looks[slot.media_id], *sizes[slot.media_id], slot.src_in, slot.src_out
                        )
                        if looks.get(slot.media_id)
                        else None
                    }
                )
                for slot in edl.slots
            ]
        }
    )


def _save(project_id: str, edl: EDL, ops: list[Any] | None, conn: Connection[Any]) -> UUID:
    """Returns the version with this cut. The same cut is stored once."""
    content = Jsonb(edl.model_dump(mode="json"))
    with conn.transaction():
        conn.execute("select 1 from projects where id = %s for update", (project_id,))
        row = conn.execute(
            "select id from edit_versions where project_id = %s and edl = %s",
            (project_id, content),
        ).fetchone()
        row = (
            row
            or conn.execute(
                "insert into edit_versions"
                "  (project_id, version_no, parent_id, edl, ops, solver_version, seed, created_by)"
                " select p.id, 1 + (select count(*) from edit_versions where project_id = p.id),"
                "  p.current_version_id, %s, %s, %s, 0, %s from projects p where p.id = %s"
                " returning id",
                (
                    *(content, Jsonb(ops or []), EDIT_VERSION if ops else SOLVER_VERSION),
                    *("user" if ops else "system", project_id),
                ),
            ).fetchone()
        )
        if not row:
            raise LookupError("the project was deleted")
    return row[0]


def _render(
    project_id: str, reel: str, version: UUID, edl: EDL, conn: Connection[Any], storage: Storage
) -> None:
    made = 0

    def one_more() -> None:
        nonlocal made
        made += 1
        # The last tenth is for joining and storing. Threads may report out of order.
        conn.execute(
            "update projects set progress = greatest(progress, %s)"
            " where id = %s and wanted_reel = %s",
            (90 * made // len(edl.slots), project_id, reel),
        )

    with TemporaryDirectory() as name:
        folder = Path(name)
        slots: dict[str, list[Slot]] = defaultdict(list)
        for slot in edl.slots:
            slots[slot.media_id].append(slot)
        with ThreadPoolExecutor(AT_ONCE) as pool:
            tasks = [
                pool.submit(_segments, project_id, media_id, shots, folder, conn, storage, one_more)
                for media_id, shots in slots.items()
            ]
        for task in tasks:
            task.result()

        silent, song, full = folder / "silent.mp4", folder / "song", folder / "full.mp4"
        join([folder / f"{slot.id}.mp4" for slot in edl.slots], silent)
        storage.download(edl.music.audio_key, song)
        add_song(silent, song, edl.music.start_s, edl.duration, full)

        for variant, video in (("no_audio", silent), ("with_audio", full)):
            key = f"projects/{project_id}/renders/{version}/reel_{variant}.mp4"
            storage.upload(video, key, "video/mp4")
            conn.execute(
                "insert into renders"
                "  (edit_version_id, kind, variant, status, video_key, duration_s, bytes)"
                " values (%s, 'final', %s, 'done', %s, %s, %s)"
                " on conflict (edit_version_id, kind, variant) do nothing",
                (version, variant, key, edl.duration, video.stat().st_size),
            )


def _segments(
    project_id: str,
    media_id: str,
    slots: list[Slot],
    folder: Path,
    conn: Connection[Any],
    storage: Storage,
    one_more: Callable[[], None],
) -> None:
    """Puts the segments that use one file into `folder`, from the cache where possible."""
    found = conn.execute(
        "select kind, sha256, proxy_key from media_items where id = %s and project_id = %s",
        (media_id, project_id),
    ).fetchone()
    if not found:
        raise LookupError("a file was deleted")
    kind, sha256, proxy_key = found
    proxy = folder / f"proxy-{media_id}"

    for slot in slots:
        frames = round((slot.end - slot.start) * FPS)
        out = folder / f"{slot.id}.mp4"
        crop = [slot.crop.start, slot.crop.end] if slot.crop else []
        spec = json.dumps([sha256, slot.src_in, frames, VERSION, *crop])
        name = hashlib.sha256(spec.encode()).hexdigest()
        cached = conn.execute(
            "update segment_cache set last_used_at = now() where project_id = %s and hash = %s"
            " returning video_key",
            (project_id, name),
        ).fetchone()
        if cached:
            storage.download(cached[0], out)
            one_more()
            continue
        if not proxy.exists():
            storage.download(proxy_key, proxy)
        render_segment(proxy, kind, slot.src_in, frames, out, slot.crop)
        key = f"projects/{project_id}/segments/{name}.mp4"
        storage.upload(out, key, "video/mp4")
        conn.execute(
            "insert into segment_cache (project_id, hash, video_key, quality)"
            " values (%s, %s, %s, 'final') on conflict do nothing",
            (project_id, name, key),
        )
        one_more()
    proxy.unlink(missing_ok=True)
