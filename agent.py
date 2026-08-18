from google import genai

from analysis_engine import build_deterministic_report
from config import get_secret


def _get_client():
    api_key = get_secret("GEMINI_API_KEY")
    if not api_key:
        return None
    try:
        return genai.Client(api_key=api_key)
    except Exception:
        return None


def analyze_stock(stock, indicators, news, signal=None, benchmark=None, competitors=None):
    safe_signal = signal or _fallback_signal()
    fallback_report = build_deterministic_report(stock, indicators, news, safe_signal, benchmark, competitors)

    client = _get_client()
    if client is None:
        return f"""
{fallback_report}

> Gemini AI report is unavailable because GEMINI_API_KEY is not configured in Streamlit secrets.
"""

    news_text = ""
    for article in news[:5]:
        news_text += f"""
Headline: {article['title']}
Summary: {article.get('summary', '')}
Publisher: {article.get('publisher', 'Unknown')}
"""

    competitor_text = "No competitor table available."
    if competitors is not None and not competitors.empty:
        competitor_text = _format_competitors_for_prompt(competitors.head(8))

    benchmark_text = benchmark or {}

    prompt = f"""
You are an expert equity research analyst and portfolio risk advisor.
Prepare a professional, balanced stock decision report. Do not promise returns.

COMPANY
Company: {stock.get('Company')}
Symbol: {stock.get('Symbol')}
Price: {stock.get('Price')}
Market cap: {stock.get('Market Cap')}
Sector: {stock.get('Sector')}
Industry: {stock.get('Industry')}
PE: {stock.get('PE Ratio')}
Forward PE: {stock.get('Forward PE')}
PEG: {stock.get('PEG Ratio')}
EPS: {stock.get('EPS')}
Revenue growth: {stock.get('Revenue Growth')}
Earnings growth: {stock.get('Earnings Growth')}
Profit margins: {stock.get('Profit Margins')}
ROE: {stock.get('Return On Equity')}
Debt/equity: {stock.get('Debt To Equity')}
Beta: {stock.get('Beta')}

TECHNICALS
{indicators}

SYSTEM DECISION SCORE
{safe_signal}

STOCK RETURN VS MARKET RETURN
Benchmark: {benchmark_text.get('Benchmark Symbol')}
Stock return: {benchmark_text.get('Stock Return')}%
Market return: {benchmark_text.get('Market Return')}%
Alpha: {benchmark_text.get('Alpha')}%
Beta vs market: {benchmark_text.get('Beta vs Market')}
Correlation: {benchmark_text.get('Correlation')}
Relative strength: {benchmark_text.get('Relative Strength')}

COMPETITORS
{competitor_text}

LATEST NEWS
{news_text}

Use this exact structure:
# Final verdict
Choose one: Buy, Hold / Accumulate, Watch, Sell / Avoid.
Explain in 3-5 bullet points.

# Stock return vs market return
Explain whether the stock is outperforming or underperforming the benchmark and why alpha matters.

# Competitor analysis
Compare valuation, growth, margins, trend, and score versus peers. Name the strongest peer if visible.

# Fundamental analysis
Discuss valuation, growth, profitability, balance-sheet risk, and business quality.

# Technical analysis
Discuss trend, RSI, MACD, support, resistance, volatility, and drawdown.

# News and sentiment
Summarize recent news and investor impact.

# Bull case
List positive factors.

# Bear case
List risks.

# Action plan
Give entry approach, risk controls, watch levels, and what would change the view.

# Confidence score
Give confidence out of 100 and explain what data limits confidence.
"""

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt,
        )
        return response.text
    except Exception as exc:
        return f"""
{fallback_report}

> AI narrative from Gemini is unavailable right now: {exc}
"""


def _format_competitors_for_prompt(competitors):
    if competitors is None or competitors.empty:
        return "No competitor table available."

    columns = [
        "Symbol",
        "Company",
        "PE",
        "Revenue growth %",
        "Profit margin %",
        "6M return %",
        "Trend",
        "Score",
        "Recommendation",
    ]
    available_columns = [column for column in columns if column in competitors.columns]
    rows = []

    for _, row in competitors[available_columns].iterrows():
        parts = [f"{column}: {row.get(column)}" for column in available_columns]
        rows.append("- " + "; ".join(parts))

    return "\n".join(rows) or "No competitor table available."


def _fallback_signal():
    return {
        "Score": 50,
        "Recommendation": "Watch",
        "Stance": "Neutral",
        "Risk Level": "Medium",
        "Risk Profile": "Balanced",
        "Component Scores": {
            "Trend": 50,
            "Momentum": 50,
            "Valuation": 50,
            "Business Quality": 50,
            "Risk": 50,
            "Relative Strength": 50,
            "Peer Position": 50,
        },
    }
