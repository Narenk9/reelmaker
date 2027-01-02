"""Prepares one uploaded file: working copy, thumbnail and facts. Safe to run twice."""

import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from psycopg import Connection
from psycopg.errors import UniqueViolation

from reelmaker_worker.engine.framing import WHOLE, visible
from reelmaker_worker.jobs.handlers.look import look
from reelmaker_worker.media.prepare import prepare
from reelmaker_worker.media.tools import BadFile
from reelmaker_worker.storage import Storage

MAX_BYTES = 4 * 1024**3  # For a whole project, as in register_media().


def ingest(media_id: str, conn: Connection[Any], storage: Storage) -> None:
    item = conn.execute(
        "select project_id, original_key from media_items"
        " where id = %s and status in ('uploaded', 'failed')",
        (media_id,),
    ).fetchone()
    if not item:
        return  # Already done, or deleted.
    project_id, original_key = item

    with TemporaryDirectory() as name:
        folder = Path(name)
        original = folder / "original"
        storage.download(original_key, original)
        with original.open("rb") as file:
            sha256 = hashlib.file_digest(file, "sha256").hexdigest()
        try:
            # The database allows each checksum once per project, so of two copies only one wins.
            # The size so far is what the browser said.
            conn.execute(
                "update media_items set sha256 = %s, bytes = %s where id = %s",
                (sha256, original.stat().st_size, media_id),
            )
            used = conn.execute(
                "select sum(bytes) from media_items where project_id = %s", (project_id,)
            ).fetchone()
            if used and used[0] > MAX_BYTES:
                return _skip(conn, media_id, "too_big")
            made = prepare(original, folder)
        except UniqueViolation:
            return _skip(conn, media_id, "duplicate")
        except BadFile as error:
            return _skip(conn, media_id, str(error))

        proxy_key = f"projects/{project_id}/proxies/{media_id}{made.proxy.suffix}"
        thumb_key = f"projects/{project_id}/thumbs/{media_id}.jpg"
        storage.upload(made.proxy, proxy_key, "video/mp4" if made.kind == "video" else "image/jpeg")
        storage.upload(made.thumb, thumb_key, "image/jpeg")

        conn.execute(
            """
            update media_items set status = 'ingested', error = null, kind = %s, width = %s,
              height = %s, duration_s = %s, fps = %s, hdr = %s,
              captured_at = coalesce(%s, captured_at), proxy_key = %s,
              thumb_key = %s
            where id = %s and status in ('uploaded', 'failed')
            """,
            (
                *(made.kind, made.width, made.height, made.duration_s, made.fps, made.hdr),
                *(made.captured_at, proxy_key, thumb_key, media_id),
            ),
        )
        # Last, because a file that isn't ready may still lose its checksum, which this refers to.
        # If the worker stops here, the file is fine, and the next reel looks at it.
        if visible(made.width, made.height) <= WHOLE:
            size = (made.width, made.height)
            look(str(project_id), sha256, made.proxy, made.kind, *size, conn)


def _skip(conn: Connection[Any], media_id: str, reason: str) -> None:
    # Without its checksum, a file that can't be used doesn't block a good copy of itself. The
    # status is checked because another worker may have finished the file in the meantime.
    conn.execute(
        "update media_items set status = 'skipped', error = %s, sha256 = null"
        " where id = %s and status in ('uploaded', 'failed')",
        (reason, media_id),
    )
