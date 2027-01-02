"""A shared Drive folder in, files ready to be prepared out. Google is a small local server."""

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest

from reelmaker_worker.jobs import runner
from reelmaker_worker.jobs.handlers import drive as handler
from reelmaker_worker.sources import drive as source
from reelmaker_worker.sources.drive import FOLDER, Drive, NotShared
from tests.integration.conftest import OWNER, PROJECT, Db, MemoryStorage, as_user

TRIP = "trip-folder-1"


class Google(BaseHTTPRequestHandler):
    """Answers like the Drive API, for folders {id: [file]} and contents {id: bytes}."""

    folders: dict[str, list[dict[str, Any]]]
    contents: dict[str, bytes]
    fails: dict[str, tuple[int, str]]
    seen: list[dict[str, str]]

    def do_GET(self) -> None:
        self.seen.append(dict(self.headers))
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if "alt" in query:
            return self._file(url.path.strip("/"))
        folder = query["q"][0].split("'")[1]
        if folder not in self.folders:
            return self._fail(404, "notFound")
        # One file a page, so that every listing has to ask again.
        at = int(query.get("pageToken", ["0"])[0])
        files = self.folders[folder]
        page: dict[str, Any] = {"files": files[at : at + 1]}
        if at + 1 < len(files):
            page["nextPageToken"] = str(at + 1)
        self._send(200, json.dumps(page).encode())

    def _file(self, name: str) -> None:
        if name in self.fails:
            return self._fail(*self.fails[name])
        self._send(200, self.contents[name])

    def _fail(self, code: int, reason: str) -> None:
        self._send(code, json.dumps({"error": {"errors": [{"reason": reason}]}}).encode())

    def _send(self, code: int, body: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        pass


def file(name: str, mime: str, body: bytes = b"12345") -> dict[str, Any]:
    Google.contents[name] = body
    return {"id": name, "name": name, "mimeType": mime, "size": str(len(body))}


@pytest.fixture(autouse=True)
def google(monkeypatch: pytest.MonkeyPatch) -> Iterator[Drive]:
    Google.contents, Google.fails, Google.seen = {}, {}, []
    Google.folders = {
        TRIP: [
            file("a.jpg", "image/jpeg"),
            {"id": "day-2", "name": "Day 2", "mimeType": FOLDER, "resourceKey": "rk"},
            {"id": "notes", "name": "notes", "mimeType": "application/vnd.google-apps.document"},
            file("b.HEIC", "application/octet-stream"),
        ],
        "day-2": [
            file("c.mov", "video/quicktime", b"1234567"),
            {"id": TRIP, "name": "round", "mimeType": FOLDER},
        ],
    }
    server = ThreadingHTTPServer(("127.0.0.1", 0), Google)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    fake = Drive("secret-key", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr(handler, "drive_from_env", lambda: fake)
    yield fake
    server.shutdown()


def test_every_folder_and_page_is_read(google: Drive) -> None:
    assert [f.id for f in google.read(TRIP, None).files] == ["a.jpg", "notes", "b.HEIC", "c.mov"]
    assert any(h.get("X-Goog-Drive-Resource-Keys") == "day-2/rk" for h in Google.seen)


def test_a_private_folder_is_not_shared(google: Drive) -> None:
    with pytest.raises(NotShared):
        google.read("someone-elses", None)


def test_a_closed_folder_inside_is_named(google: Drive) -> None:
    del Google.folders["day-2"]
    found = google.read(TRIP, None)
    assert (found.closed, len(found.files)) == (["Day 2"], 3)


def test_more_than_the_limit_is_said(google: Drive, monkeypatch: pytest.MonkeyPatch) -> None:
    assert not google.read(TRIP, None).more
    monkeypatch.setattr(source, "MAX_FILES", 2)
    assert google.read(TRIP, None).more
    monkeypatch.undo()
    monkeypatch.setattr(source, "MAX_FOLDERS", 1)
    assert google.read(TRIP, None).more


def ask(db: Db, folder: str = TRIP) -> None:
    with as_user(db, OWNER):
        db.execute("select import_drive(%s, %s)", (PROJECT, folder))


def found(db: Db) -> tuple[dict[str, Any], dict[str, str]]:
    project = db.execute("select import from projects where id = %s", (PROJECT,)).fetchone()
    assert project
    files = db.execute("select filename, status from media_items").fetchall()
    return project[0], {str(name): str(status) for name, status in files}


@pytest.fixture
def only_drive(monkeypatch: pytest.MonkeyPatch, project: None) -> None:
    monkeypatch.setitem(runner.HANDLERS, "ingest", lambda *_: None)


@pytest.mark.usefixtures("only_drive")
def test_a_folder_is_copied(db: Db, storage: MemoryStorage) -> None:
    ask(db)
    assert runner.drain(db, storage, "w1") == 4, "the import, and one file each to prepare"
    result, files = found(db)
    assert result.pop("id")
    assert result == {
        "state": "done",
        "copied": 3,
        "refused": [{"name": "notes", "problem": "type"}],
        "unnamed": 0,
        "more": False,
    }
    assert files == {"a.jpg": "uploaded", "b.HEIC": "uploaded", "c.mov": "uploaded"}
    assert sorted(storage.files.values()) == [b"12345", b"12345", b"1234567"]
    assert all(key.startswith(f"projects/{PROJECT}/originals/") for key in storage.files)
    payload = db.execute("select payload from jobs where type = 'drive'").fetchone()
    assert payload == ({"project_id": str(PROJECT)},), "the link is not kept"


@pytest.mark.usefixtures("only_drive")
def test_a_file_google_keeps_back_is_named(db: Db, storage: MemoryStorage) -> None:
    Google.fails["a.jpg"] = (403, "cannotDownloadFile")
    ask(db)
    runner.drain(db, storage, "w1")
    result, files = found(db)
    assert {"name": "a.jpg", "problem": "not_downloadable"} in result["refused"]
    assert set(files) == {"b.HEIC", "c.mov"}


@pytest.mark.usefixtures("only_drive")
def test_a_second_try_goes_on(db: Db, storage: MemoryStorage) -> None:
    Google.fails["a.jpg"] = (403, "userRateLimitExceeded")
    ask(db)
    runner.drain(db, storage, "w1")
    result, files = found(db)
    assert (result["state"], files["c.mov"], files["a.jpg"]) == ("running", "uploaded", "pending")
    error = db.execute("select error from jobs where type = 'drive'").fetchone()
    assert error and "secret-key" not in error[0] and TRIP not in error[0]

    Google.fails.clear()
    db.execute("update jobs set run_after = now() where status = 'queued'")
    runner.drain(db, storage, "w1")
    result, files = found(db)
    assert result["state"] == "done"
    assert [r["name"] for r in result["refused"]] == ["notes"], "its own files are no news"
    assert files["a.jpg"] == "uploaded" and storage.writes == 3


@pytest.mark.usefixtures("only_drive")
@pytest.mark.parametrize(
    ("folder", "problem"), [("private-one", "not_shared"), ("empty-one-1", "nothing_there")]
)
def test_a_folder_without_files(db: Db, storage: MemoryStorage, folder: str, problem: str) -> None:
    Google.folders["empty-one-1"] = []
    ask(db, folder)
    runner.drain(db, storage, "w1")
    result, _ = found(db)
    assert (result["state"], result["problem"]) == ("failed", problem)


@pytest.mark.usefixtures("only_drive")
def test_the_last_try_names_what_did_not_come(db: Db, storage: MemoryStorage) -> None:
    Google.fails["a.jpg"] = (500, "backendError")
    ask(db)
    db.execute("update jobs set attempts = max_attempts - 1")
    runner.drain(db, storage, "w1")
    result, files = found(db)
    assert {"name": "a.jpg", "problem": "not_downloadable"} in result["refused"]
    assert (result["copied"], set(files)) == (2, {"b.HEIC", "c.mov"})


@pytest.mark.usefixtures("only_drive")
def test_sharing_turned_off_between_tries(db: Db, storage: MemoryStorage) -> None:
    Google.fails["a.jpg"] = (500, "backendError")
    ask(db)
    runner.drain(db, storage, "w1")
    Google.folders.clear()
    db.execute("update jobs set run_after = now() where status = 'queued'")
    runner.drain(db, storage, "w1")
    result, files = found(db)
    assert result["problem"] == "not_shared"
    assert set(files) == {"b.HEIC", "c.mov"}, "nothing keeps waiting"


@pytest.mark.usefixtures("only_drive")
def test_an_import_that_ended_is_left_alone(db: Db, storage: MemoryStorage) -> None:
    ask(db)
    db.execute("""update projects set import = '{"id": "newer", "state": "running"}'""")
    runner.drain(db, storage, "w1")
    assert found(db) == ({"id": "newer", "state": "running"}, {})
