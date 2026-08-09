import math

import pandas as pd


def _is_number(value):
    return isinstance(value, (int, float)) and not math.isnan(value)


def _fmt(value, suffix="", decimals=2):
    if not _is_number(value):
        return "N/A"
    return f"{value:,.{decimals}f}{suffix}"


def _money(value, currency=""):
    if not _is_number(value):
        return "N/A"
    symbol = f"{currency} " if currency else ""
    return f"{symbol}{value:,.2f}"


def _score_rsi(rsi):
    if not _is_number(rsi):
        return 50
    if 45 <= rsi <= 60:
        return 70
    if 35 <= rsi < 45 or 60 < rsi <= 70:
        return 60
    if 25 <= rsi < 35:
        return 55
    if rsi > 80:
        return 25
    if rsi > 70:
        return 40
    return 35


def _score_trend(indicators):
    price = indicators.get("Last Close")
    sma50 = indicators.get("SMA 50")
    sma200 = indicators.get("SMA 200")
    score = 50

    if _is_number(price) and _is_number(sma50):
        score += 15 if price > sma50 else -15
    if _is_number(price) and _is_number(sma200):
        score += 20 if price > sma200 else -20
    if indicators.get("Trend") == "Bullish":
        score += 10
    elif indicators.get("Trend") == "Bearish":
        score -= 10

    return max(0, min(100, score))


def _score_momentum(indicators):
    score = 50
    histogram = indicators.get("Histogram")
    macd = indicators.get("MACD")
    signal = indicators.get("Signal")

    if _is_number(histogram):
        score += 20 if histogram > 0 else -20
    if _is_number(macd) and _is_number(signal):
        score += 10 if macd > signal else -10

    return max(0, min(100, score))


def _score_valuation(stock):
    pe = stock.get("PE Ratio")
    eps = stock.get("EPS")
    peg = stock.get("PEG Ratio")
    score = 50

    if _is_number(pe):
        if pe <= 0:
            score -= 25
        elif pe < 15:
            score += 20
        elif pe <= 30:
            score += 5
        elif pe <= 50:
            score -= 10
        else:
            score -= 25

    if _is_number(peg):
        if peg < 1:
            score += 10
        elif peg > 2:
            score -= 10

    if _is_number(eps):
        score += 10 if eps > 0 else -20

    return max(0, min(100, score))


def _score_quality(stock):
    score = 50
    for key in ["Profit Margins", "Return On Equity", "Revenue Growth", "Earnings Growth"]:
        value = stock.get(key)
        if _is_number(value):
            score += 8 if value > 0 else -8
    debt_to_equity = stock.get("Debt To Equity")
    if _is_number(debt_to_equity):
        if debt_to_equity < 80:
            score += 8
        elif debt_to_equity > 200:
            score -= 12
    return max(0, min(100, score))


def _score_risk(stock, indicators):
    beta = stock.get("Beta")
    volatility = indicators.get("Annualized Volatility")
    drawdown = indicators.get("Max Drawdown")
    score = 70

    if _is_number(beta):
        if beta > 1.5:
            score -= 20
        elif beta > 1.2:
            score -= 10
        elif beta < 0.8:
            score += 5

    if _is_number(volatility):
        if volatility > 45:
            score -= 25
        elif volatility > 30:
            score -= 10
        elif volatility < 20:
            score += 10

    if _is_number(drawdown):
        if drawdown < -35:
            score -= 20
        elif drawdown < -20:
            score -= 10

    return max(0, min(100, score))


def _score_relative_strength(benchmark):
    if not benchmark:
        return 50
    alpha = benchmark.get("Alpha")
    if not _is_number(alpha):
        return 50
    if alpha >= 15:
        return 90
    if alpha >= 7:
        return 75
    if alpha >= 0:
        return 60
    if alpha >= -7:
        return 45
    return 25


def _score_peer_position(symbol, competitors):
    if competitors is None or getattr(competitors, "empty", True):
        return 50
    df = competitors.copy()
    if "Score" not in df or "Symbol" not in df:
        return 50
    df["Score"] = pd.to_numeric(df["Score"], errors="coerce")
    df = df.dropna(subset=["Score"])
    if df.empty:
        return 50
    selected = df[df["Symbol"].str.upper() == symbol.upper()]
    if selected.empty:
        return 50
    selected_score = selected["Score"].iloc[0]
    percentile = (df["Score"] <= selected_score).mean()
    return round(35 + (percentile * 55), 2)


def build_signal(stock, indicators, news=None, risk_profile="Balanced", benchmark=None, competitors=None):
    weights = {
        "Conservative": {"trend": 0.16, "momentum": 0.12, "valuation": 0.20, "quality": 0.16, "risk": 0.24, "relative": 0.08, "peers": 0.04},
        "Balanced": {"trend": 0.22, "momentum": 0.18, "valuation": 0.18, "quality": 0.14, "risk": 0.14, "relative": 0.10, "peers": 0.04},
        "Aggressive": {"trend": 0.24, "momentum": 0.24, "valuation": 0.14, "quality": 0.10, "risk": 0.08, "relative": 0.14, "peers": 0.06},
    }.get(risk_profile, {"trend": 0.22, "momentum": 0.18, "valuation": 0.18, "quality": 0.14, "risk": 0.14, "relative": 0.10, "peers": 0.04})

    component_scores = {
        "Trend": _score_trend(indicators),
        "Momentum": round((_score_momentum(indicators) + _score_rsi(indicators.get("RSI"))) / 2, 2),
        "Valuation": _score_valuation(stock),
        "Business Quality": _score_quality(stock),
        "Risk": _score_risk(stock, indicators),
        "Relative Strength": _score_relative_strength(benchmark),
        "Peer Position": _score_peer_position(stock.get("Symbol", ""), competitors),
    }

    total_score = (
        component_scores["Trend"] * weights["trend"]
        + component_scores["Momentum"] * weights["momentum"]
        + component_scores["Valuation"] * weights["valuation"]
        + component_scores["Business Quality"] * weights["quality"]
        + component_scores["Risk"] * weights["risk"]
        + component_scores["Relative Strength"] * weights["relative"]
        + component_scores["Peer Position"] * weights["peers"]
    )

    if total_score >= 72:
        recommendation = "Buy"
        stance = "Bullish"
    elif total_score >= 58:
        recommendation = "Hold / Accumulate"
        stance = "Constructive"
    elif total_score >= 44:
        recommendation = "Watch"
        stance = "Neutral"
    else:
        recommendation = "Sell / Avoid"
        stance = "Bearish"

    risk_level = "High"
    if component_scores["Risk"] >= 70:
        risk_level = "Low"
    elif component_scores["Risk"] >= 50:
        risk_level = "Medium"

    return {
        "Score": round(total_score, 2),
        "Recommendation": recommendation,
        "Stance": stance,
        "Risk Level": risk_level,
        "Component Scores": component_scores,
        "Risk Profile": risk_profile,
        "News Count": len(news or []),
    }


def build_watch_points(stock, indicators):
    points = []
    price = indicators.get("Last Close") or stock.get("Price")
    support = indicators.get("Support")
    resistance = indicators.get("Resistance")
    atr = indicators.get("ATR")

    if _is_number(price) and _is_number(support):
        points.append(f"Support zone: {_money(support, stock.get('Currency'))}")
    if _is_number(price) and _is_number(resistance):
        points.append(f"Resistance zone: {_money(resistance, stock.get('Currency'))}")
    if _is_number(atr):
        points.append(f"Average true range: {_fmt(atr)} points")
    if _is_number(indicators.get("Volume Ratio")):
        points.append(f"Volume vs 20-day average: {_fmt(indicators['Volume Ratio'], 'x')}")

    return points or ["Not enough historical data to calculate reliable watch levels."]


def build_snapshot_table(stock, indicators, signal, benchmark=None):
    rows = [
        ("Recommendation", signal["Recommendation"]),
        ("AI stance", signal["Stance"]),
        ("Composite score", f"{signal['Score']}/100"),
        ("Risk level", signal["Risk Level"]),
        ("Trend", indicators.get("Trend", "N/A")),
        ("RSI", _fmt(indicators.get("RSI"))),
        ("Stock return", _fmt(benchmark.get("Stock Return"), "%") if benchmark else "N/A"),
        ("Market return", _fmt(benchmark.get("Market Return"), "%") if benchmark else "N/A"),
        ("Alpha vs market", _fmt(benchmark.get("Alpha"), "%") if benchmark else "N/A"),
        ("Annualized volatility", _fmt(indicators.get("Annualized Volatility"), "%")),
        ("Max drawdown", _fmt(indicators.get("Max Drawdown"), "%")),
        ("Market cap", stock.get("Market Cap")),
        ("Sector", stock.get("Sector") or "N/A"),
    ]
    return pd.DataFrame(rows, columns=["Metric", "Value"])


def build_deterministic_report(stock, indicators, news, signal, benchmark=None, competitors=None):
    company = stock.get("Company") or stock.get("Symbol") or "This company"
    currency = stock.get("Currency") or ""
    watch_points = "\n".join(f"- {point}" for point in build_watch_points(stock, indicators))
    components = signal["Component Scores"]

    news_summary = "No recent news was available from Yahoo Finance."
    if news:
        headlines = [f"- {article.get('title', 'Untitled')} ({article.get('publisher', 'Unknown')})" for article in news[:5]]
        news_summary = "\n".join(headlines)

    benchmark_text = "Benchmark data was unavailable."
    if benchmark:
        benchmark_text = (
            f"Stock return {_fmt(benchmark.get('Stock Return'), '%')} vs "
            f"market return {_fmt(benchmark.get('Market Return'), '%')}; "
            f"alpha {_fmt(benchmark.get('Alpha'), '%')}; "
            f"relative strength: **{benchmark.get('Relative Strength', 'N/A')}**."
        )

    peer_text = "Peer data was unavailable."
    if competitors is not None and not competitors.empty:
        top = competitors.sort_values("Score", ascending=False).head(3)
        peer_lines = []
        for _, row in top.iterrows():
            peer_lines.append(
                f"- {row.get('Symbol')}: score {row.get('Score')}, {row.get('Recommendation')}, 6M return {_fmt(row.get('6M return %'), '%')}"
            )
        peer_text = "\n".join(peer_lines)

    return f"""
## Professional stock report

**Company:** {company}  
**Symbol:** {stock.get("Symbol", "N/A")}  
**Recommendation:** {signal["Recommendation"]}  
**Composite score:** {signal["Score"]}/100  
**Risk profile used:** {signal["Risk Profile"]}  

### Executive view
The model stance is **{signal["Stance"]}** with **{signal["Risk Level"].lower()}** estimated risk. Price is {_money(indicators.get("Last Close") or stock.get("Price"), currency)}, with the trend classified as **{indicators.get("Trend", "N/A")}**.

### Return vs market
{benchmark_text}

### Competitor position
{peer_text}

### Technical analysis
- RSI: {_fmt(indicators.get("RSI"))}
- MACD / signal / histogram: {_fmt(indicators.get("MACD"))} / {_fmt(indicators.get("Signal"))} / {_fmt(indicators.get("Histogram"))}
- SMA 50 / SMA 200: {_money(indicators.get("SMA 50"), currency)} / {_money(indicators.get("SMA 200"), currency)}
- Volatility: {_fmt(indicators.get("Annualized Volatility"), "%")} annualized

### Fundamental snapshot
- PE ratio: {_fmt(stock.get("PE Ratio"))}
- Forward PE: {_fmt(stock.get("Forward PE"))}
- EPS: {_fmt(stock.get("EPS"))}
- Revenue growth: {_fmt((stock.get("Revenue Growth") or 0) * 100 if _is_number(stock.get("Revenue Growth")) else None, "%")}
- Profit margin: {_fmt((stock.get("Profit Margins") or 0) * 100 if _is_number(stock.get("Profit Margins")) else None, "%")}
- Beta: {_fmt(stock.get("Beta"))}

### Score breakdown
- Trend: {components["Trend"]}/100
- Momentum: {components["Momentum"]}/100
- Valuation: {components["Valuation"]}/100
- Business quality: {components["Business Quality"]}/100
- Risk: {components["Risk"]}/100
- Relative strength: {components["Relative Strength"]}/100
- Peer position: {components["Peer Position"]}/100

### Trading levels to watch
{watch_points}

### Latest news inputs
{news_summary}

### Decision checklist
- Prefer buying when price trend, market-relative strength, and peer rank all agree.
- Avoid chasing overbought rallies unless fundamentals and news confirm momentum.
- Use support/resistance and volatility to size positions and define stop-loss risk.

### Risk notes
This is decision support, not financial advice. Validate the thesis with fresh filings, broker research, market conditions, and your own risk tolerance before investing.
"""

