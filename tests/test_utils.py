"""Tests for src/utils/async_utils.py (truncate, bump_llm_calls, run_async)."""

from src.utils.async_utils import bump_llm_calls, run_async, truncate


def test_truncate_clips_long_string():
    assert truncate("abcdefghij", 4) == "abcd"


def test_truncate_preserves_short_string_and_stringifies_objects():
    assert truncate("abc", 10) == "abc"
    assert truncate({"a": 12345}, 6) == "{'a': "


def test_bump_llm_calls_returns_delta():
    assert bump_llm_calls({"llm_calls": 5}) == 1
    assert bump_llm_calls({"llm_calls": 5}, count=2) == 2


def test_run_async_executes_coroutine():
    async def add(a, b):
        return a + b

    assert run_async(add(2, 3)) == 5
