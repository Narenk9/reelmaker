"""Copies a shared Drive folder into the project. A second try goes on where the first stopped."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from psycopg import Connection
from psycopg.types.json import Jsonb

from reelmaker_worker.sources.drive import Drive, DriveFile, NotDownloadable, NotShared
from reelmaker_worker.storage import Storage

MAX_REFUSED = 50  # The page names at most this many.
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
    return Drive(os.environ["GOOGLE_DRIVE_API_KEY"])


def import_drive(payload: dict[str, Any], conn: Connection[Any], storage: Storage) -> None:
    project, drive = payload["project_id"], drive_from_env()
    try:
        files = list(drive.files(payload["folder"], payload.get("resource_key")))
    except NotShared:
        return _end(conn, project, {"state": "failed", "problem": "not_shared"})
    if not files:
        return _end(conn, project, {"state": "failed", "problem": "nothing_there"})

    row = conn.execute(
        "select register_media(%s, %s, 'drive')", (project, Jsonb([_claims(f) for f in files]))
    ).fetchone()
    assert row
    # A second try finds the files of the first one again. They are no news.
    ours = {
        (name, size)
        for name, size in conn.execute(
            "select filename, bytes from media_items where project_id = %s and source = 'drive'",
            (project,),
        )
    }
    refused: list[dict[str, str]] = []
    for file, answer in zip(files, row[0], strict=True):
        if "problem" in answer:
            if answer["problem"] != "already_added" or (file.name, file.size) not in ours:
                refused.append({"name": file.name, "problem": answer["problem"]})
            continue
        try:
            _copy(drive, file, answer["key"], storage)
        except NotDownloadable:
            conn.execute("delete from media_items where id = %s", (answer["id"],))
            refused.append({"name": file.name, "problem": "not_downloadable"})
        else:
            conn.execute("select finish_import(%s)", (answer["id"],))
    _end(conn, project, {"state": "done", "refused": refused[:MAX_REFUSED]})


def _claims(file: DriveFile) -> dict[str, Any]:
    known = file.mime in TYPES.values()
    mime = file.mime if known else TYPES.get(file.name.rpartition(".")[2].lower(), file.mime)
    return {"name": file.name, "type": mime, "bytes": file.size}


def _copy(drive: Drive, file: DriveFile, key: str, storage: Storage) -> None:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "file"
        drive.download(file, path)
        storage.upload(path, key, _claims(file)["type"])


def _end(conn: Connection[Any], project: str, result: dict[str, Any]) -> None:
    conn.execute("update projects set import = %s where id = %s", (Jsonb(result), project))
