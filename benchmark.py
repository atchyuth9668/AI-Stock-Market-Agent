import math

import pandas as pd
import yfinance as yf


DEFAULT_BENCHMARKS = {
    "India": "^NSEI",
    "USA": "^GSPC",
}


def get_default_benchmark(market):
    return DEFAULT_BENCHMARKS.get(market, "^GSPC")


def get_benchmark_history(symbol, period="1y", interval="1d"):
    ticker = yf.Ticker(symbol)
    return ticker.history(period=period, interval=interval, auto_adjust=False)


def compare_with_market(stock_history, benchmark_symbol, period="1y", interval="1d"):
    benchmark_history = get_benchmark_history(benchmark_symbol, period, interval)
    if stock_history is None or stock_history.empty or benchmark_history is None or benchmark_history.empty:
        return _empty_comparison(benchmark_symbol)

    stock_close = _close_series(stock_history, "Stock")
    market_close = _close_series(benchmark_history, "Market")
    aligned = pd.concat([stock_close, market_close], axis=1).dropna()

    if len(aligned) < 10:
        return _empty_comparison(benchmark_symbol)

    stock_returns = aligned["Stock"].pct_change().dropna()
    market_returns = aligned["Market"].pct_change().dropna()
    common = pd.concat([stock_returns, market_returns], axis=1).dropna()
    common.columns = ["Stock", "Market"]

    stock_total = _total_return(aligned["Stock"])
    market_total = _total_return(aligned["Market"])
    beta = _beta(common["Stock"], common["Market"])
    correlation = common["Stock"].corr(common["Market"]) if len(common) > 2 else None
    alpha = None if stock_total is None or market_total is None else stock_total - market_total

    return {
        "Benchmark Symbol": benchmark_symbol,
        "Stock Return": _round(stock_total),
        "Market Return": _round(market_total),
        "Alpha": _round(alpha),
        "Beta vs Market": _round(beta),
        "Correlation": _round(correlation),
        "Stock Volatility": _round(common["Stock"].std() * math.sqrt(252) * 100) if len(common) > 2 else None,
        "Market Volatility": _round(common["Market"].std() * math.sqrt(252) * 100) if len(common) > 2 else None,
        "Relative Strength": _relative_strength(stock_total, market_total),
        "Return Table": _return_table(aligned),
    }


def _close_series(history, name):
    df = history.copy()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df["Close"].rename(name)


def _return_table(aligned):
    windows = {"1M": 21, "3M": 63, "6M": 126, "1Y": 252}
    rows = []
    for label, days in windows.items():
        if len(aligned) > days:
            stock_return = _window_return(aligned["Stock"], days)
            market_return = _window_return(aligned["Market"], days)
            rows.append({
                "Period": label,
                "Stock return %": _round(stock_return),
                "Market return %": _round(market_return),
                "Outperformance %": _round(stock_return - market_return if stock_return is not None and market_return is not None else None),
            })
    if not rows:
        rows.append({
            "Period": "Available",
            "Stock return %": _round(_total_return(aligned["Stock"])),
            "Market return %": _round(_total_return(aligned["Market"])),
            "Outperformance %": _round(_total_return(aligned["Stock"]) - _total_return(aligned["Market"])),
        })
    return pd.DataFrame(rows)


def _window_return(series, days):
    return ((series.iloc[-1] / series.iloc[-days - 1]) - 1) * 100


def _total_return(series):
    if series.empty or series.iloc[0] == 0:
        return None
    return ((series.iloc[-1] / series.iloc[0]) - 1) * 100


def _beta(stock_returns, market_returns):
    variance = market_returns.var()
    if variance is None or variance == 0 or math.isnan(variance):
        return None
    return stock_returns.cov(market_returns) / variance


def _relative_strength(stock_return, market_return):
    if stock_return is None or market_return is None:
        return "Unknown"
    difference = stock_return - market_return
    if difference >= 10:
        return "Strong outperformer"
    if difference >= 2:
        return "Moderate outperformer"
    if difference > -2:
        return "In line with market"
    if difference > -10:
        return "Moderate underperformer"
    return "Weak underperformer"


def _empty_comparison(benchmark_symbol):
    return {
        "Benchmark Symbol": benchmark_symbol,
        "Stock Return": None,
        "Market Return": None,
        "Alpha": None,
        "Beta vs Market": None,
        "Correlation": None,
        "Stock Volatility": None,
        "Market Volatility": None,
        "Relative Strength": "Insufficient data",
        "Return Table": pd.DataFrame(columns=["Period", "Stock return %", "Market return %", "Outperformance %"]),
    }


def _round(value, decimals=2):
    if value is None or pd.isna(value):
        return None
    return round(float(value), decimals)
