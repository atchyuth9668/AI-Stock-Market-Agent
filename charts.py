import pandas as pd
import plotly.graph_objects as go
from ta.trend import SMAIndicator, EMAIndicator


def get_chart(history):
    """
    Generate a candlestick chart with moving averages.

    Parameters:
        history (DataFrame): Historical OHLCV data

    Returns:
        Plotly Figure
    """

    if history.empty:
        fig = go.Figure()
        fig.update_layout(title="No historical data available")
        return fig

    # Make a copy
    df = history.copy()

    # Flatten MultiIndex columns if needed
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    # Moving Averages
    df["SMA20"] = SMAIndicator(
        close=df["Close"],
        window=20
    ).sma_indicator()

    df["SMA50"] = SMAIndicator(
        close=df["Close"],
        window=50
    ).sma_indicator()

    df["EMA20"] = EMAIndicator(
        close=df["Close"],
        window=20
    ).ema_indicator()

    fig = go.Figure()

    # Candlestick
    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name="Candlestick"
        )
    )

    # SMA20
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["SMA20"],
            mode="lines",
            name="SMA 20"
        )
    )

    # SMA50
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["SMA50"],
            mode="lines",
            name="SMA 50"
        )
    )

    # EMA20
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["EMA20"],
            mode="lines",
            name="EMA 20"
        )
    )

    fig.update_layout(
        title="Stock Price Chart",
        xaxis_title="Date",
        yaxis_title="Price",
        xaxis_rangeslider_visible=False,
        height=700,
        template="plotly_white"
    )

    return fig