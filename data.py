import pickle

import pandas as pd
import yfinance as yf


def get_stock_bundle(symbol, period="1y", interval="1d"):
    ticker = yf.Ticker(symbol)
    history = ticker.history(period=period, interval=interval, auto_adjust=False)

    bundle = {
        "symbol": symbol,
        "info": ticker.info or {},
        "history": history,
        "news": ticker.news or [],
        "recommendations": _safe_attr(ticker, "recommendations"),
        "financials": _safe_attr(ticker, "financials"),
        "quarterly_financials": _safe_attr(ticker, "quarterly_financials"),
        "balance_sheet": _safe_attr(ticker, "balance_sheet"),
        "cashflow": _safe_attr(ticker, "cashflow"),
        "dividends": _safe_attr(ticker, "dividends"),
        "actions": _safe_attr(ticker, "actions"),
    }

    return _make_pickle_safe(bundle)


def _safe_attr(ticker, name):
    try:
        return getattr(ticker, name)
    except Exception:
        return None


def _make_pickle_safe(value):
    if isinstance(value, dict):
        return {key: _make_pickle_safe(item) for key, item in value.items() if key != "ticker"}
    if isinstance(value, list):
        return [_make_pickle_safe(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_make_pickle_safe(item) for item in value)
    if isinstance(value, (pd.DataFrame, pd.Series, str, int, float, bool, type(None))):
        return value

    try:
        pickle.dumps(value)
        return value
    except Exception:
        return str(value)
