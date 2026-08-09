def get_stock_data(bundle):
    info = bundle["info"]

    return {
        "Company": info.get("longName") or info.get("shortName"),
        "Symbol": info.get("symbol") or bundle.get("symbol"),
        "Price": info.get("currentPrice") or info.get("regularMarketPrice"),
        "Previous Close": info.get("previousClose"),
        "Open": info.get("open"),
        "High": info.get("dayHigh"),
        "Low": info.get("dayLow"),
        "52 Week High": info.get("fiftyTwoWeekHigh"),
        "52 Week Low": info.get("fiftyTwoWeekLow"),
        "Volume": info.get("volume"),
        "Average Volume": info.get("averageVolume"),
        "Market Cap": _compact_number(info.get("marketCap")),
        "Market Cap Raw": info.get("marketCap"),
        "Enterprise Value": _compact_number(info.get("enterpriseValue")),
        "PE Ratio": info.get("trailingPE"),
        "Forward PE": info.get("forwardPE"),
        "PEG Ratio": info.get("pegRatio"),
        "Price To Book": info.get("priceToBook"),
        "Sector": info.get("sector"),
        "Industry": info.get("industry"),
        "Country": info.get("country"),
        "Dividend Yield": info.get("dividendYield"),
        "EPS": info.get("trailingEps"),
        "Forward EPS": info.get("forwardEps"),
        "Beta": info.get("beta"),
        "Book Value": info.get("bookValue"),
        "Profit Margins": info.get("profitMargins"),
        "Revenue Growth": info.get("revenueGrowth"),
        "Earnings Growth": info.get("earningsGrowth"),
        "Debt To Equity": info.get("debtToEquity"),
        "Return On Equity": info.get("returnOnEquity"),
        "Currency": info.get("currency"),
        "Exchange": info.get("exchange"),
        "Website": info.get("website"),
        "Summary": info.get("longBusinessSummary"),
    }


def _compact_number(value):
    if not isinstance(value, (int, float)):
        return value
    units = [(1_000_000_000_000, "T"), (1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")]
    for divider, suffix in units:
        if abs(value) >= divider:
            return f"{value / divider:.2f}{suffix}"
    return f"{value:,.0f}"
