"""Checkpointer used by LangGraph to persist conversation threads (Postgres or bounded in-memory)."""

from collections import OrderedDict
from functools import lru_cache
import threading

import psycopg
from psycopg.rows import dict_row

from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres import PostgresSaver

from src.config.session import resolve_database_url

DEFAULT_MAX_MEMORY_THREADS = 100


class BoundedMemorySaver(MemorySaver):
    """In-memory checkpointer that evicts the least-recently-used thread beyond max_threads."""

    def __init__(self, max_threads: int = DEFAULT_MAX_MEMORY_THREADS):
        super().__init__()
        if max_threads < 1:
            raise ValueError("max_threads must be at least 1")
        self.max_threads = max_threads
        self._lru: OrderedDict[str, None] = OrderedDict()
        self._lock = threading.Lock()

    def put(self, config, checkpoint, metadata, new_versions):
        result = super().put(config, checkpoint, metadata, new_versions)
        thread_id = (config or {}).get("configurable", {}).get("thread_id")
        if thread_id is not None:
            with self._lock:
                self._lru[thread_id] = None
                self._lru.move_to_end(thread_id)
                while len(self._lru) > self.max_threads:
                    oldest_tid, _ = self._lru.popitem(last=False)
                    self.delete_thread(oldest_tid)
        return result


@lru_cache(maxsize=4)
def get_connection(database_url: str) -> psycopg.Connection:
    return psycopg.connect(
        database_url,
        autocommit=True,
        row_factory=dict_row,
    )


@lru_cache(maxsize=1)
def get_memory_checkpointer() -> BoundedMemorySaver:
    """Shared bounded in-memory checkpointer for local/demo runs without Postgres."""

    return BoundedMemorySaver(max_threads=DEFAULT_MAX_MEMORY_THREADS)


@lru_cache(maxsize=4)
def get_checkpointer(database_url: str | None = None):
    """Return PostgresSaver when database_url is set, otherwise BoundedMemorySaver."""

    if not database_url:
        return get_memory_checkpointer()

    checkpointer = PostgresSaver(get_connection(database_url))
    checkpointer.setup()

    return checkpointer


def get_session_checkpointer():
    """Checkpointer for whichever database URL the current session resolves to."""

    return get_checkpointer(resolve_database_url())
