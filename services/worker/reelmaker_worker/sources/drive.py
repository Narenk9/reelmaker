"""Reads a Google Drive folder that is shared with "Anyone with the link". Nobody signs in."""

import json
import shutil
from collections.abc import Iterator
from dataclasses import dataclass, field
from http.client import HTTPException, HTTPResponse
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pydantic import BaseModel, Field

API = "https://www.googleapis.com/drive/v3/files"
FOLDER = "application/vnd.google-apps.folder"
MAX_FOLDERS = 50  # Counting the folders inside the shared one.
MAX_FILES = 1000  # A project takes 200, and the rest are named as left out.
TIMEOUT_S = 60
# Trying again doesn't help with these. Everything else may pass.
REFUSED = {
    "notFound",
    "insufficientFilePermissions",
    "cannotDownloadFile",
    "cannotDownloadAbusiveFile",
    "downloadQuotaExceeded",
    "fileNotDownloadable",
}


class NotShared(Exception):
    """The folder doesn't exist, or not everyone with the link may see it."""


class NotDownloadable(Exception):
    """Google doesn't give out this file."""


class DriveError(Exception):
    """Google can't be reached, or is too busy. It may work later."""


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
class Listing:
    files: list[DriveFile] = field(default_factory=list[DriveFile])
    closed: list[str] = field(default_factory=list[str])
    """Folders inside the shared one that we may not see."""
    more: bool = False
    """Whether there is more than we read."""


@dataclass
class Drive:
    api_key: str
    api: str = API

    def read(self, folder: str, resource_key: str | None) -> Listing:
        """Every file in the folder and the folders inside it, up to a limit."""
        found = Listing()
        waiting, seen = [(folder, "", resource_key)], {folder}
        while waiting:
            parent, name, parent_key = waiting.pop(0)
            try:
                for file in self._children(parent, parent_key):
                    if file.mime != FOLDER:
                        if len(found.files) == MAX_FILES:
                            found.more = True
                            return found
                        found.files.append(file)
                    elif len(seen) == MAX_FOLDERS:
                        found.more = True
                    elif file.id not in seen:
                        seen.add(file.id)
                        waiting.append((file.id, file.name, file.resource_key))
            except NotDownloadable as error:
                if parent == folder:
                    raise NotShared from error
                found.closed.append(name)
        return found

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
            with self._get(f"?{urlencode(query)}", folder, resource_key) as answer:
                page = _Page.model_validate_json(answer.read())
            yield from page.files
            if not page.next_page:
                return
            query["pageToken"] = page.next_page

    def download(self, file: DriveFile, path: Path) -> None:
        address = f"/{file.id}?alt=media&supportsAllDrives=true"
        try:
            with self._get(address, file.id, file.resource_key) as answer, path.open("wb") as out:
                shutil.copyfileobj(answer, out, 1024 * 1024)
        except (OSError, HTTPException) as error:
            raise DriveError(type(error).__name__) from None
        if path.stat().st_size != file.size:
            raise DriveError("Google Drive sent a file of another size")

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
            raise DriveError(f"Google Drive answered {error.code} {reason}") from None


def _reason(error: HTTPError) -> str:
    try:
        return str(json.loads(error.read())["error"]["errors"][0]["reason"])
    except (ValueError, KeyError, IndexError, TypeError):
        return "unknown"
