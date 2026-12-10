"""Tests for BoundedMemorySaver fallback, LRU cap, and PostgresSaver selection."""

from unittest.mock import MagicMock, patch

from langgraph.checkpoint.base import empty_checkpoint

from src.clients.checkpointer import (
    BoundedMemorySaver,
    get_checkpointer,
    get_memory_checkpointer,
)
from src.config.session import Credentials, credential_status, use_credentials


def test_no_database_url_uses_bounded_memory_saver():
    get_checkpointer.cache_clear()
    get_memory_checkpointer.cache_clear()

    cp = get_checkpointer(None)
    assert isinstance(cp, BoundedMemorySaver)


def test_with_database_url_uses_postgres_saver():
    get_checkpointer.cache_clear()

    fake_conn = MagicMock()
    fake_saver = MagicMock()

    with patch("src.clients.checkpointer.get_connection", return_value=fake_conn) as mock_conn, \
         patch("src.clients.checkpointer.PostgresSaver", return_value=fake_saver) as mock_pg:
        cp = get_checkpointer("postgresql://user:pass@localhost:5432/db?sslmode=require")

    mock_conn.assert_called_once()
    mock_pg.assert_called_once_with(fake_conn)
    fake_saver.setup.assert_called_once()
    assert cp is fake_saver


def test_bounded_memory_saver_caps_threads_with_lru_eviction():
    saver = BoundedMemorySaver(max_threads=3)

    for idx, tid in enumerate(["t1", "t2", "t3"], start=1):
        cfg = {"configurable": {"thread_id": tid, "checkpoint_ns": ""}}
        cp = empty_checkpoint()
        saver.put(cfg, cp, {"step": idx}, {})

    # Touch t1 so t2 becomes the least-recently-used thread
    saver.put({"configurable": {"thread_id": "t1", "checkpoint_ns": ""}}, empty_checkpoint(), {"step": 4}, {})

    # Adding t4 should evict t2, keeping t1, t3, t4
    saver.put({"configurable": {"thread_id": "t4", "checkpoint_ns": ""}}, empty_checkpoint(), {"step": 5}, {})

    assert set(saver._lru.keys()) == {"t1", "t3", "t4"}
    assert "t2" not in saver.storage
    assert saver.get_tuple({"configurable": {"thread_id": "t2"}}) is None
    assert saver.get_tuple({"configurable": {"thread_id": "t1"}}) is not None


def test_ready_true_with_only_groq_key():
    with use_credentials(Credentials(groq_api_key="gsk_demo_only", database_url=None)):
        status = credential_status()

    assert status["ready"] is True
    assert status["missing"] == []
    assert status["storage_mode"] == "memory"
    assert status["credentials"]["DATABASE_URL"]["required"] is False
