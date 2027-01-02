"""Copies a shared Drive folder into the project. A second try goes on where the first stopped."""

import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from psycopg import Connection
from psycopg.types.json import Jsonb

from reelmaker_worker.sources.drive import Drive, DriveError, DriveFile, NotDownloadable, NotShared
from reelmaker_worker.storage import Storage

log = logging.getLogger(__name__)
MAX_NAMED = 50  # The page names at most this many refused files.
MAX_IN_A_ROW = 5  # After this many failures, Google is busy or down, so the rest waits too.
# As in the web app (lib/uploads.ts). Drive doesn't know the type of some files.
TYPES = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "heic": "image/heic",
    "heif": "image/heif",
    "png": "image/png",
    "webp": "image/webp",
    "mp4": "video/mp4",
    "mov": "video/quicktime",
}


def drive_from_env() -> Drive:
    key = os.environ.get("GOOGLE_DRIVE_API_KEY")
    if not key:
        raise RuntimeError("GOOGLE_DRIVE_API_KEY is not set")
    return Drive(key)


def import_drive(payload: dict[str, Any], conn: Connection[Any], storage: Storage) -> None:
    project, import_id = payload["project_id"], payload["import_id"]

    def end(result: dict[str, Any]) -> None:
        conn.execute("select end_import(%s, %s, %s)", (project, import_id, Jsonb(result)))

    current = conn.execute(
        "select 1 from projects where id = %s and import ->> 'id' = %s"
        " and import ->> 'state' = 'running'",
        (project, import_id),
    ).fetchone()
    if not current:
        return  # An earlier try ended it, or the project is gone.
    drive = drive_from_env()
    try:
        found = drive.read(payload["folder"], payload.get("resource_key"))
    except NotShared:
        return end({"state": "failed", "problem": "not_shared"})
    if not (found.files or found.closed):
        return end({"state": "failed", "problem": "nothing_there"})

    row = conn.execute(
        "select register_media(%s, %s, 'drive')",
        (project, Jsonb([_claims(file) for file in found.files])),
    ).fetchone()
    assert row
    refused = [(name, "closed") for name in found.closed]
    left: list[DriveFile] = []  # Might work later.
    copied = in_a_row = 0
    for file, answer in zip(found.files, row[0], strict=True):
        if "problem" in answer:
            refused.append((file.name, answer["problem"]))
        elif answer.get("done"):
            copied += 1
        elif in_a_row == MAX_IN_A_ROW:
            left.append(file)
        else:
            try:
                _copy(drive, file, answer["key"], storage)
            except NotDownloadable:
                refused.append((file.name, "not_downloadable"))
            except DriveError as error:
                log.warning("a file from Google Drive did not come: %s", error)
                left.append(file)
                in_a_row += 1
            else:
                conn.execute("select finish_import(%s)", (answer["id"],))
                copied += 1
                in_a_row = 0
    if left and not _is_last_try(conn, import_id):
        raise DriveError(f"{len(left)} files did not come yet")
    refused += [(file.name, "not_downloadable") for file in left]
    end(
        {
            "state": "done",
            "copied": copied,
            "refused": [{"name": n, "problem": p} for n, p in refused[:MAX_NAMED]],
            "unnamed": max(0, len(refused) - MAX_NAMED),
            "more": found.more,
        }
    )


def _is_last_try(conn: Connection[Any], import_id: str) -> bool:
    return bool(
        conn.execute(
            "select 1 from jobs where type = 'drive' and payload ->> 'import_id' = %s"
            " and attempts >= max_attempts",
            (import_id,),
        ).fetchone()
    )


def _claims(file: DriveFile) -> dict[str, Any]:
    known = file.mime in TYPES.values()
    mime = file.mime if known else TYPES.get(file.name.rpartition(".")[2].lower(), file.mime)
    return {"name": file.name, "type": mime, "bytes": file.size, "ref": file.id}


def _copy(drive: Drive, file: DriveFile, key: str, storage: Storage) -> None:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "file"
        drive.download(file, path)
        storage.upload(path, key, _claims(file)["type"])
