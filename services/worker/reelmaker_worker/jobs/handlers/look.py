"""Looks for faces in files, once for each. Kept with the project, and deleted with the file."""

import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Literal

from psycopg import Connection
from psycopg.types.json import Jsonb

from reelmaker_worker.analysis.faces import VERSION, find_faces
from reelmaker_worker.engine.framing import WHOLE, Look, focus, visible
from reelmaker_worker.media.tools import BadFile
from reelmaker_worker.storage import Storage

AT_ONCE = 2  # Files. Both tools use several cores themselves.
log = logging.getLogger(__name__)


def looks_at(
    project_id: str, media: list[str], conn: Connection[Any], storage: Storage
) -> dict[str, list[Look]]:
    """What was seen in each file that has to be cropped."""
    rows = conn.execute(
        "select m.id, m.kind, m.sha256, m.proxy_key, m.width, m.height, a.local"
        " from media_items m left join media_analyses a using (project_id, sha256)"
        " where m.project_id = %s and m.id = any(%s::uuid[]) and m.sha256 is not null",
        (project_id, media),
    ).fetchall()
    wide = [row for row in rows if visible(row[4], row[5]) <= WHOLE]

    def one(row: tuple[Any, ...]) -> tuple[str, list[Look]]:
        id, kind, sha256, proxy_key, width, height, local = row
        if local and local.get("faces_by") == VERSION:
            return str(id), [Look(time, faces) for time, faces in local["faces"]]
        with TemporaryDirectory() as name:
            proxy = Path(name) / "proxy"
            storage.download(proxy_key, proxy)
            looks = look(project_id, sha256, proxy, kind, width, height, conn)
        return str(id), looks

    with ThreadPoolExecutor(AT_ONCE) as pool:
        return dict(pool.map(one, wide))


def look(
    project_id: str,
    sha256: str,
    proxy: Path,
    kind: Literal["photo", "video"],
    width: int,
    height: int,
    conn: Connection[Any],
) -> list[Look]:
    """Without an answer the reel shows the middle, which is better than no reel."""
    try:
        looks = find_faces(proxy, kind, width, height)
    except BadFile as error:
        log.warning("could not look for faces: %r", error)
        return []  # Not stored, so that the next reel tries again.
    found = {
        "faces_by": VERSION,
        "faces": [[one.time, one.faces] for one in looks if one.faces],
        "focus": focus(looks, width, height),
    }
    conn.execute(
        # The file may be deleted by now.
        "insert into media_analyses (project_id, sha256, local)"
        " select project_id, sha256, %s from media_items where project_id = %s and sha256 = %s"
        " on conflict (project_id, sha256) do update"
        " set local = coalesce(media_analyses.local, '{}') || excluded.local",
        (Jsonb(found), project_id, sha256),
    )
    return looks
