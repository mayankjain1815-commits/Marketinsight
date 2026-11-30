"""Regression test: get_stock_price must report missing price data, not a failure.

yfinance returns an empty ``info`` dict for a ticker with no quote data.  The
tool already has a "No price data available for <ticker>" message for a missing
price, but indexing ``info['regularMarketPrice']`` raises KeyError first, so
the generic "try again later" error is returned instead.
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
        "marketinsight_stock_price_under_test",
        REPO_ROOT / "MarketInsight" / "utils" / "tools.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeStock:
    def __init__(self, ticker, info):
        self.info = info


def test_empty_info_returns_no_price_data_message(tools_module, monkeypatch):
    monkeypatch.setattr(
        tools_module.yf, "Ticker", lambda ticker: _FakeStock(ticker, {})
    )

    result = tools_module.get_stock_price("NOTREAL")

    assert result == "No price data available for NOTREAL"


def test_none_price_returns_no_price_data_message(tools_module, monkeypatch):
    monkeypatch.setattr(
        tools_module.yf,
        "Ticker",
        lambda ticker: _FakeStock(ticker, {"regularMarketPrice": None}),
    )

    result = tools_module.get_stock_price("NOTREAL")

    assert result == "No price data available for NOTREAL"


def test_available_price_is_still_returned(tools_module, monkeypatch):
    monkeypatch.setattr(
        tools_module.yf,
        "Ticker",
        lambda ticker: _FakeStock(ticker, {"regularMarketPrice": 123.45}),
    )

    result = tools_module.get_stock_price("AAPL")

    assert result == 123.45
