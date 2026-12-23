"""Regression test: get_ticker must report no match when search returns no quotes.

Yahoo's search endpoint returns an empty ``quotes`` list when no company
matches the query.  The tool should surface that as a "not found" result,
not as a transient retrieval failure.
"""
import importlib.util
import sys
import types
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def _install_stubs():
    if "yfinance" not in sys.modules:
        yf = types.ModuleType("yfinance")
        yf.Ticker = object  # replaced by tests
        sys.modules["yfinance"] = yf

    if "requests" not in sys.modules:
        req = types.ModuleType("requests")
        req.get = lambda *a, **k: None
        sys.modules["requests"] = req

    if "langchain" not in sys.modules:
        langchain = types.ModuleType("langchain")
        langchain_tools = types.ModuleType("langchain.tools")

        def tool(name=None, description=None):
            def deco(fn):
                return fn
            return deco

        langchain_tools.tool = tool
        langchain.tools = langchain_tools
        sys.modules["langchain"] = langchain
        sys.modules["langchain.tools"] = langchain_tools


@pytest.fixture()
def tools_module(monkeypatch):
    _install_stubs()
    monkeypatch.syspath_prepend(str(REPO_ROOT))
    spec = importlib.util.spec_from_file_location(
        "marketinsight_tools_ticker_no_match_under_test",
        REPO_ROOT / "MarketInsight" / "utils" / "tools.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeResponse:
    status_code = 200

    def __init__(self, quotes):
        self._quotes = quotes

    def json(self):
        return {"quotes": self._quotes}


def test_no_quotes_returns_no_match_message(tools_module, monkeypatch):
    monkeypatch.setattr(
        tools_module.requests,
        "get",
        lambda url, **kwargs: _FakeResponse([]),
    )

    result = tools_module.get_ticker("Nonexistent Company XYZ")

    assert result == "No ticker found for Nonexistent Company XYZ"


def test_missing_quotes_key_returns_no_match_message(tools_module, monkeypatch):
    class _Resp:
        status_code = 200

        def json(self):
            return {}

    monkeypatch.setattr(tools_module.requests, "get", lambda url, **kwargs: _Resp())

    result = tools_module.get_ticker("Nonexistent Company XYZ")

    assert result == "No ticker found for Nonexistent Company XYZ"
