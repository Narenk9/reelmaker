"""Private file storage. Workers are the only code that reads or writes whole files."""

import threading
from pathlib import Path
from typing import Any, Protocol

import boto3
from boto3.s3.transfer import TransferConfig


class Storage(Protocol):
    def download(self, key: str, path: Path) -> None: ...
    def upload(self, path: Path, key: str, content_type: str) -> None: ...


class R2Storage:
    """Each thread gets its own client, and a transfer starts no threads of its own. OpenSSL crashed
    the whole worker when two threads opened connections with the same client at once."""

    def __init__(self, account_id: str, access_key_id: str, secret_access_key: str, bucket: str):
        self._bucket = bucket
        self._options = {
            "endpoint_url": f"https://{account_id}.r2.cloudflarestorage.com",
            "region_name": "auto",
            "aws_access_key_id": access_key_id,
            "aws_secret_access_key": secret_access_key,
        }
        self._config = TransferConfig(use_threads=False)
        self._mine = threading.local()

    def client(self) -> Any:
        """The client of this thread."""
        if not hasattr(self._mine, "client"):
            # A session of its own, because the default one isn't made for threads.
            session: Any = boto3.Session()
            self._mine.client = session.client("s3", **self._options)
        return self._mine.client

    def download(self, key: str, path: Path) -> None:
        self.client().download_file(self._bucket, key, str(path), Config=self._config)

    def upload(self, path: Path, key: str, content_type: str) -> None:
        extra = {"ContentType": content_type}
        self.client().upload_file(
            str(path), self._bucket, key, ExtraArgs=extra, Config=self._config
        )
