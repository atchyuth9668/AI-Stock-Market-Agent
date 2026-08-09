import pandas as pd
import yfinance as yf

from analysis_engine import build_signal
from indicators import get_indicators
from stock import get_stock_data


DEFAULT_COMPETITORS = {
    "AAPL": ["MSFT", "GOOGL", "AMZN", "META", "NVDA"],
    "MSFT": ["AAPL", "GOOGL", "AMZN", "ORCL", "ADBE"],
    "GOOGL": ["META", "MSFT", "AMZN", "AAPL", "NFLX"],
    "AMZN": ["WMT", "COST", "MSFT", "GOOGL", "BABA"],
    "META": ["GOOGL", "SNAP", "PINS", "AAPL", "MSFT"],
    "NVDA": ["AMD", "INTC", "AVGO", "QCOM", "TSM"],
    "TSLA": ["F", "GM", "RIVN", "NIO", "TM"],
    "JPM": ["BAC", "WFC", "C", "GS", "MS"],
    "RELIANCE.NS": ["ONGC.NS", "IOC.NS", "BPCL.NS", "TATAPOWER.NS", "ADANIENT.NS"],
    "TCS.NS": ["INFY.NS", "WIPRO.NS", "HCLTECH.NS", "TECHM.NS", "LTIM.NS"],
    "INFY.NS": ["TCS.NS", "WIPRO.NS", "HCLTECH.NS", "TECHM.NS", "LTIM.NS"],
    "HDFCBANK.NS": ["ICICIBANK.NS", "SBIN.NS", "KOTAKBANK.NS", "AXISBANK.NS", "INDUSINDBK.NS"],
    "ICICIBANK.NS": ["HDFCBANK.NS", "SBIN.NS", "KOTAKBANK.NS", "AXISBANK.NS", "INDUSINDBK.NS"],
    "SBIN.NS": ["HDFCBANK.NS", "ICICIBANK.NS", "AXISBANK.NS", "BANKBARODA.NS", "PNB.NS"],
    "ITC.NS": ["HINDUNILVR.NS", "NESTLEIND.NS", "BRITANNIA.NS", "DABUR.NS", "MARICO.NS"],
    "HINDUNILVR.NS": ["ITC.NS", "NESTLEIND.NS", "BRITANNIA.NS", "DABUR.NS", "MARICO.NS"],
    "TATAMOTORS.NS": ["M&M.NS", "MARUTI.NS", "BAJAJ-AUTO.NS", "HEROMOTOCO.NS", "EICHERMOT.NS"],
    "MARUTI.NS": ["TATAMOTORS.NS", "M&M.NS", "BAJAJ-AUTO.NS", "HEROMOTOCO.NS", "EICHERMOT.NS"],
    "SUNPHARMA.NS": ["DRREDDY.NS", "CIPLA.NS", "DIVISLAB.NS", "LUPIN.NS", "AUROPHARMA.NS"],
    "BHARTIARTL.NS": ["IDEA.NS", "INDUSTOWER.NS", "TATACOMM.NS", "RELIANCE.NS"],
    "TATASTEEL.NS": ["JSWSTEEL.NS", "HINDALCO.NS", "JINDALSTEL.NS", "SAIL.NS", "NMDC.NS"],
}

INDIA_SECTOR_PEERS = {
    "Technology": ["TCS.NS", "INFY.NS", "HCLTECH.NS", "WIPRO.NS", "TECHM.NS"],
    "Technology Services": ["TCS.NS", "INFY.NS", "HCLTECH.NS", "WIPRO.NS", "TECHM.NS"],
    "Financial Services": ["HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "AXISBANK.NS", "KOTAKBANK.NS"],
    "Consumer Defensive": ["ITC.NS", "HINDUNILVR.NS", "NESTLEIND.NS", "BRITANNIA.NS", "DABUR.NS"],
    "Consumer Cyclical": ["TATAMOTORS.NS", "MARUTI.NS", "M&M.NS", "BAJAJ-AUTO.NS", "EICHERMOT.NS"],
    "Healthcare": ["SUNPHARMA.NS", "DRREDDY.NS", "CIPLA.NS", "DIVISLAB.NS", "LUPIN.NS"],
    "Energy": ["RELIANCE.NS", "ONGC.NS", "IOC.NS", "BPCL.NS", "OIL.NS"],
    "Communication Services": ["BHARTIARTL.NS", "IDEA.NS", "INDUSTOWER.NS", "TATACOMM.NS", "RELIANCE.NS"],
    "Industrials": ["LT.NS", "SIEMENS.NS", "ABB.NS", "BEL.NS", "HAL.NS"],
    "Basic Materials": ["TATASTEEL.NS", "JSWSTEEL.NS", "HINDALCO.NS", "ULTRACEMCO.NS", "GRASIM.NS"],
}

USA_SECTOR_PEERS = {
    "Technology": ["AAPL", "MSFT", "GOOGL", "NVDA", "ORCL"],
    "Technology Services": ["AAPL", "MSFT", "GOOGL", "NVDA", "ORCL"],
    "Consumer Cyclical": ["AMZN", "TSLA", "HD", "NKE", "SBUX"],
    "Consumer Defensive": ["WMT", "COST", "PG", "KO", "PEP"],
    "Financial Services": ["JPM", "BAC", "WFC", "GS", "MS"],
    "Healthcare": ["JNJ", "PFE", "MRK", "ABBV", "UNH"],
    "Energy": ["XOM", "CVX", "COP", "SLB", "EOG"],
    "Communication Services": ["GOOGL", "META", "NFLX", "DIS", "TMUS"],
    "Industrials": ["GE", "CAT", "HON", "UNP", "RTX"],
    "Basic Materials": ["LIN", "SHW", "FCX", "NEM", "DOW"],
}


def suggest_competitors(symbol, stock=None, market=None, limit=5):
    normalized = symbol.upper()
    india_stock = _is_india_stock(normalized, stock, market)

    exact_peers = _exact_peer_match(normalized)
    if exact_peers:
        return _clean_peers(exact_peers, normalized, india_stock, limit)

    sector = (stock or {}).get("Sector")
    sector_peers = INDIA_SECTOR_PEERS if india_stock else USA_SECTOR_PEERS
    if sector in sector_peers:
        return _clean_peers(sector_peers[sector], normalized, india_stock, limit)

    return _clean_peers(_fallback_market_peers(india_stock), normalized, india_stock, limit)


def analyze_competitors(symbols, period="1y"):
    rows = []
    for symbol in symbols:
        try:
            ticker = yf.Ticker(symbol)
            history = ticker.history(period=period, interval="1d", auto_adjust=False)
            if history is None or history.empty:
                rows.append(_minimal_peer_row(symbol, "Price history unavailable"))
                continue

            info = _safe_info(ticker)
            bundle = {"symbol": symbol, "info": info, "history": history}
            stock = get_stock_data(bundle)
            indicators = get_indicators(history)
            signal = build_signal(stock, indicators, risk_profile="Balanced")
            rows.append({
                "Symbol": symbol,
                "Company": stock.get("Company") or symbol,
                "Price": stock.get("Price") or indicators.get("Last Close"),
                "Market cap": stock.get("Market Cap"),
                "PE": stock.get("PE Ratio"),
                "Forward PE": stock.get("Forward PE"),
                "Revenue growth %": _percent(stock.get("Revenue Growth")),
                "Profit margin %": _percent(stock.get("Profit Margins")),
                "ROE %": _percent(stock.get("Return On Equity")),
                "1M return %": indicators.get("1M Return"),
                "6M return %": indicators.get("6M Return"),
                "Volatility %": indicators.get("Annualized Volatility"),
                "Trend": indicators.get("Trend"),
                "Score": signal.get("Score"),
                "Recommendation": signal.get("Recommendation"),
                "Status": "Loaded",
            })
        except Exception as exc:
            rows.append(_minimal_peer_row(symbol, f"Load failed: {exc}"))
    return pd.DataFrame(rows)


def rank_competitors(peer_df, selected_symbol):
    if peer_df is None or peer_df.empty:
        return peer_df
    ranked = peer_df.copy()
    numeric_columns = ["Score", "6M return %", "Revenue growth %", "Profit margin %", "ROE %"]
    for column in numeric_columns:
        if column in ranked.columns:
            ranked[column] = pd.to_numeric(ranked[column], errors="coerce")
    sort_columns = [column for column in ["Score", "6M return %"] if column in ranked.columns]
    if sort_columns:
        ranked = ranked.sort_values(sort_columns, ascending=False, na_position="last")
    ranked.insert(0, "Rank", range(1, len(ranked) + 1))
    ranked["Selected"] = ranked["Symbol"].str.upper() == selected_symbol.upper()
    return ranked


def _exact_peer_match(symbol):
    if symbol in DEFAULT_COMPETITORS:
        return DEFAULT_COMPETITORS[symbol]

    base_symbol = symbol.replace(".NS", "").replace(".BO", "")
    for key, peers in DEFAULT_COMPETITORS.items():
        if key.replace(".NS", "").replace(".BO", "") == base_symbol:
            return peers
    return []


def _is_india_stock(symbol, stock=None, market=None):
    stock = stock or {}
    exchange = str(stock.get("Exchange") or "").upper()
    country = str(stock.get("Country") or "").lower()
    currency = str(stock.get("Currency") or "").upper()
    return (
        market == "India"
        or symbol.endswith(".NS")
        or symbol.endswith(".BO")
        or exchange in {"NSI", "BSE", "NSE"}
        or country == "india"
        or currency == "INR"
    )


def _clean_peers(peers, selected_symbol, india_stock, limit):
    cleaned = []
    for peer in peers:
        peer_symbol = peer.upper()
        if peer_symbol == selected_symbol:
            continue
        if india_stock and not (peer_symbol.endswith(".NS") or peer_symbol.endswith(".BO")):
            continue
        if not india_stock and (peer_symbol.endswith(".NS") or peer_symbol.endswith(".BO")):
            continue
        if peer_symbol not in cleaned:
            cleaned.append(peer_symbol)
        if len(cleaned) >= limit:
            break

    if len(cleaned) < limit:
        for peer in _fallback_market_peers(india_stock):
            if peer != selected_symbol and peer not in cleaned:
                cleaned.append(peer)
            if len(cleaned) >= limit:
                break
    return cleaned[:limit]


def _fallback_market_peers(india_stock):
    if india_stock:
        return ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS"]
    return ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA"]


def _safe_info(ticker):
    try:
        return ticker.info or {}
    except Exception:
        return {}


def _minimal_peer_row(symbol, status):
    return {
        "Symbol": symbol,
        "Company": symbol,
        "Price": None,
        "Market cap": None,
        "PE": None,
        "Forward PE": None,
        "Revenue growth %": None,
        "Profit margin %": None,
        "ROE %": None,
        "1M return %": None,
        "6M return %": None,
        "Volatility %": None,
        "Trend": None,
        "Score": None,
        "Recommendation": None,
        "Status": status,
    }


def _percent(value):
    if isinstance(value, (int, float)):
        return round(value * 100, 2)
    return None
