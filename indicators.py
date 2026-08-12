import numpy as np
import pandas as pd
from ta.momentum import RSIIndicator
from ta.trend import ADXIndicator, EMAIndicator, MACD, SMAIndicator
from ta.volatility import AverageTrueRange, BollingerBands


def get_indicators(history):
    if history is None or history.empty:
        return _empty_indicators()

    df = _prepare_history(history)
    if len(df) < 35:
        return _empty_indicators(last_close=_safe_last(df, "Close"))

    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    volume = df["Volume"]

    df["RSI"] = RSIIndicator(close=close, window=14).rsi()
    macd = MACD(close=close)
    df["MACD"] = macd.macd()
    df["Signal"] = macd.macd_signal()
    df["Histogram"] = macd.macd_diff()
    df["SMA 20"] = SMAIndicator(close=close, window=20).sma_indicator()
    df["SMA 50"] = SMAIndicator(close=close, window=50).sma_indicator()
    df["SMA 200"] = SMAIndicator(close=close, window=200).sma_indicator() if len(df) >= 200 else np.nan
    df["EMA 20"] = EMAIndicator(close=close, window=20).ema_indicator()

    bollinger = BollingerBands(close=close, window=20, window_dev=2)
    df["Bollinger High"] = bollinger.bollinger_hband()
    df["Bollinger Low"] = bollinger.bollinger_lband()
    df["ATR"] = AverageTrueRange(high=high, low=low, close=close, window=14).average_true_range()

    if len(df) >= 28:
        df["ADX"] = ADXIndicator(high=high, low=low, close=close, window=14).adx()
    else:
        df["ADX"] = np.nan

    df["Volume MA 20"] = volume.rolling(20).mean()
    returns = close.pct_change().dropna()
    latest = df.iloc[-1]
    last_close = _number(latest.get("Close"))

    annualized_volatility = None
    max_drawdown = None
    one_month_return = None
    three_month_return = None
    six_month_return = None

    if not returns.empty:
        annualized_volatility = returns.std() * np.sqrt(252) * 100
        cumulative = (1 + returns).cumprod()
        max_drawdown = ((cumulative / cumulative.cummax()) - 1).min() * 100

    if len(close) > 21:
        one_month_return = ((close.iloc[-1] / close.iloc[-22]) - 1) * 100
    if len(close) > 63:
        three_month_return = ((close.iloc[-1] / close.iloc[-64]) - 1) * 100
    if len(close) > 126:
        six_month_return = ((close.iloc[-1] / close.iloc[-127]) - 1) * 100

    recent_window = df.tail(min(60, len(df)))
    support = recent_window["Low"].min()
    resistance = recent_window["High"].max()
    trend = _classify_trend(last_close, latest.get("SMA 50"), latest.get("SMA 200"), latest.get("MACD"), latest.get("Signal"))

    return {
        "Last Close": _round(last_close),
        "RSI": _round(latest.get("RSI")),
        "MACD": _round(latest.get("MACD")),
        "Signal": _round(latest.get("Signal")),
        "Histogram": _round(latest.get("Histogram")),
        "SMA 20": _round(latest.get("SMA 20")),
        "SMA 50": _round(latest.get("SMA 50")),
        "SMA 200": _round(latest.get("SMA 200")),
        "EMA 20": _round(latest.get("EMA 20")),
        "Bollinger High": _round(latest.get("Bollinger High")),
        "Bollinger Low": _round(latest.get("Bollinger Low")),
        "ATR": _round(latest.get("ATR")),
        "ADX": _round(latest.get("ADX")),
        "Volume Ratio": _round(latest.get("Volume") / latest.get("Volume MA 20") if latest.get("Volume MA 20") else None),
        "Support": _round(support),
        "Resistance": _round(resistance),
        "Annualized Volatility": _round(annualized_volatility),
        "Max Drawdown": _round(max_drawdown),
        "1M Return": _round(one_month_return),
        "3M Return": _round(three_month_return),
        "6M Return": _round(six_month_return),
        "Trend": trend,
    }


def _prepare_history(history):
    df = history.copy()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df.dropna(subset=["Open", "High", "Low", "Close"])


def _classify_trend(price, sma50, sma200, macd, signal):
    bullish_price = _valid(price) and _valid(sma50) and price > sma50
    bearish_price = _valid(price) and _valid(sma50) and price < sma50
    long_bullish = not _valid(sma200) or price > sma200
    long_bearish = _valid(sma200) and price < sma200
    macd_bullish = _valid(macd) and _valid(signal) and macd > signal
    macd_bearish = _valid(macd) and _valid(signal) and macd < signal

    if bullish_price and long_bullish and macd_bullish:
        return "Bullish"
    if bearish_price and long_bearish and macd_bearish:
        return "Bearish"
    return "Mixed"


def _empty_indicators(last_close=None):
    return {
        "Last Close": last_close,
        "RSI": None,
        "MACD": None,
        "Signal": None,
        "Histogram": None,
        "SMA 20": None,
        "SMA 50": None,
        "SMA 200": None,
        "EMA 20": None,
        "Bollinger High": None,
        "Bollinger Low": None,
        "ATR": None,
        "ADX": None,
        "Volume Ratio": None,
        "Support": None,
        "Resistance": None,
        "Annualized Volatility": None,
        "Max Drawdown": None,
        "1M Return": None,
        "3M Return": None,
        "6M Return": None,
        "Trend": "Insufficient data",
    }


def _safe_last(df, column):
    if df is None or df.empty or column not in df:
        return None
    return _round(df[column].iloc[-1])


def _valid(value):
    return value is not None and not pd.isna(value)


def _number(value):
    if not _valid(value):
        return None
    return float(value)


def _round(value, decimals=2):
    if not _valid(value):
        return None
    return round(float(value), decimals)
