"""Private file storage. Workers are the only code that reads or writes whole files."""

from pathlib import Path
from typing import Any, Protocol

import boto3


class Storage(Protocol):
    def download(self, key: str, path: Path) -> None: ...
    def upload(self, path: Path, key: str, content_type: str) -> None: ...


class R2Storage:
    def __init__(self, account_id: str, access_key_id: str, secret_access_key: str, bucket: str):
        self._bucket = bucket
        self._client: Any = boto3.client(  # pyright: ignore[reportUnknownMemberType]
            "s3",
            endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
            region_name="auto",
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
        )

    def download(self, key: str, path: Path) -> None:
        self._client.download_file(self._bucket, key, str(path))

    def upload(self, path: Path, key: str, content_type: str) -> None:
        self._client.upload_file(
            str(path), self._bucket, key, ExtraArgs={"ContentType": content_type}
        )
