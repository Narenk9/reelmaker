"""Connections to the real storage are not tested here."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from typing import Any

from reelmaker_worker.storage import R2Storage


def test_threads_never_share_a_client() -> None:
    storage = R2Storage("account", "key", "secret", "bucket")
    together = Barrier(4)

    def clients(_: int) -> tuple[Any, Any]:
        together.wait()
        return storage.client(), storage.client()

    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(clients, range(4)))
    assert all(first is again for first, again in found), "a thread keeps its connections"
    contexts = {id(first._endpoint.http_session._manager) for first, _ in found}
    assert len(contexts) == 4, "nor their connections"
