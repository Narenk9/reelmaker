"""Reads a Google Drive folder that is shared with "Anyone with the link". Nobody signs in."""

import json
import shutil
from collections.abc import Iterator
from dataclasses import dataclass
from http.client import HTTPResponse
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pydantic import BaseModel, Field

API = "https://www.googleapis.com/drive/v3/files"
FOLDER = "application/vnd.google-apps.folder"
MAX_FOLDERS = 50  # Counting the folders inside the shared one.
TIMEOUT_S = 60
# Trying again doesn't help with these. Everything else may pass.
REFUSED = {
    "notFound",
    "cannotDownloadFile",
    "cannotDownloadAbusiveFile",
    "downloadQuotaExceeded",
    "fileNotDownloadable",
}


class NotShared(Exception):
    """The folder doesn't exist, or not everyone with the link may see it."""


class NotDownloadable(Exception):
    """Google doesn't give out this file."""


class DriveFile(BaseModel):
    id: str
    name: str
    mime: str = Field(alias="mimeType")
    size: int = 0  # Google's own documents have none.
    resource_key: str | None = Field(default=None, alias="resourceKey")


class _Page(BaseModel):
    files: list[DriveFile]
    next_page: str | None = Field(default=None, alias="nextPageToken")


@dataclass
class Drive:
    api_key: str
    api: str = API

    def files(self, folder: str, resource_key: str | None) -> Iterator[DriveFile]:
        """Every file in the folder and the folders inside it."""
        waiting, seen = [(folder, resource_key)], {folder}
        while waiting:
            parent, parent_key = waiting.pop(0)
            for file in self._children(parent, parent_key):
                if file.mime != FOLDER:
                    yield file
                elif file.id not in seen and len(seen) < MAX_FOLDERS:
                    seen.add(file.id)
                    waiting.append((file.id, file.resource_key))

    def _children(self, folder: str, resource_key: str | None) -> Iterator[DriveFile]:
        query = {
            "q": f"'{folder}' in parents and trashed = false",
            "fields": "nextPageToken,files(id,name,mimeType,size,resourceKey)",
            "orderBy": "name",
            "pageSize": "1000",
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true",
        }
        while True:
            try:
                with self._get(f"?{urlencode(query)}", folder, resource_key) as answer:
                    page = _Page.model_validate_json(answer.read())
            except NotDownloadable as error:
                raise NotShared from error
            yield from page.files
            if not page.next_page:
                return
            query["pageToken"] = page.next_page

    def download(self, file: DriveFile, path: Path) -> None:
        with (
            self._get(
                f"/{file.id}?alt=media&supportsAllDrives=true", file.id, file.resource_key
            ) as a,
            path.open("wb") as out,
        ):
            shutil.copyfileobj(a, out, 1024 * 1024)
        if path.stat().st_size != file.size:
            raise ConnectionError("Google Drive sent a file of another size")

    def _get(self, path: str, item: str, resource_key: str | None) -> HTTPResponse:
        # The key goes in a header, because addresses end up in logs and errors.
        headers = {"X-Goog-Api-Key": self.api_key}
        if resource_key:
            headers["X-Goog-Drive-Resource-Keys"] = f"{item}/{resource_key}"
        try:
            return urlopen(Request(self.api + path, headers=headers), timeout=TIMEOUT_S)
        except HTTPError as error:
            reason = _reason(error)
            if reason in REFUSED:
                raise NotDownloadable(reason) from None
            # Without the address, which has the folder in it.
            raise ConnectionError(f"Google Drive answered {error.code} {reason}") from None


def _reason(error: HTTPError) -> str:
    try:
        return str(json.loads(error.read())["error"]["errors"][0]["reason"])
    except (ValueError, KeyError, IndexError, TypeError):
        return "unknown"
