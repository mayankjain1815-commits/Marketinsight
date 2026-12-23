"""Regression test: get_ticker must report when no ticker matches a company.

Yahoo's search endpoint returns {"quotes": []} when no symbol matches the
query. Indexing quotes[0] raised IndexError, which was caught by the broad
exception handler and surfaced as a generic retrieval failure instead of the
clear "no ticker found" result.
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
        "marketinsight_tools_ticker_no_results_under_test",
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


def test_get_ticker_empty_quotes_returns_no_match_message(tools_module, monkeypatch):
    monkeypatch.setattr(
        tools_module.requests,
        "get",
        lambda *a, **k: _FakeResponse([]),
    )

    result = tools_module.get_ticker("NoSuchCompanyXYZ")

    assert result == "No ticker found for NoSuchCompanyXYZ"


def test_get_ticker_missing_symbol_returns_no_match_message(tools_module, monkeypatch):
    monkeypatch.setattr(
        tools_module.requests,
        "get",
        lambda *a, **k: _FakeResponse([{"shortname": "Something"}]),
    )

    result = tools_module.get_ticker("MysteryCo")

    assert result == "No ticker found for MysteryCo"
