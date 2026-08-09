import streamlit as st

from agent import analyze_stock
from analysis_engine import build_signal, build_snapshot_table, build_watch_points
from benchmark import compare_with_market, get_default_benchmark
from charts import get_chart
from competitors import analyze_competitors, rank_competitors, suggest_competitors
from data import get_stock_bundle
from indicators import get_indicators
from news import get_news
from news_ai import analyze_news
from search import search_company
from stock import get_stock_data


st.set_page_config(
    page_title="Pro AI stock market agent",
    page_icon=":material/monitoring:",
    layout="wide",
)

st.session_state.setdefault("analysis", None)
st.session_state.setdefault("last_symbol", None)


def reset_benchmark_for_market():
    st.session_state.benchmark_symbol = get_default_benchmark(st.session_state.market)


@st.cache_resource(ttl="5m", max_entries=30, show_spinner=False)
def load_stock_bundle(symbol, period, interval):
    return get_stock_bundle(symbol, period=period, interval=interval)


@st.cache_data(ttl="5m", max_entries=30, show_spinner=False)
def load_benchmark(history, benchmark_symbol, period, interval):
    return compare_with_market(history, benchmark_symbol, period=period, interval=interval)


@st.cache_data(ttl="15m", max_entries=30, show_spinner=False)
def load_competitors(symbols, period):
    return analyze_competitors(symbols, period=period)


@st.cache_data(ttl="15m", max_entries=30, show_spinner=False)
def load_news_report(news):
    return analyze_news(news)


def fmt(value, suffix=""):
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:,.2f}{suffix}"
    if isinstance(value, int):
        return f"{value:,}{suffix}"
    return value


def metric_delta(value, suffix="%"):
    if value is None:
        return None
    return f"{value:+.2f}{suffix}"


def fallback_competitor_rows(symbols):
    return [
        {"Symbol": peer, "Status": "Selected automatically", "Note": "Yahoo details unavailable"}
        for peer in symbols[1:]
    ]


def build_research_pack(symbol, period, interval, benchmark_symbol, risk_profile, market):
    bundle = load_stock_bundle(symbol, period, interval)
    stock = get_stock_data(bundle)
    indicators = get_indicators(bundle["history"])
    news = get_news(bundle)
    benchmark = load_benchmark(bundle["history"], benchmark_symbol, period, interval)

    peer_symbols = suggest_competitors(symbol, stock, market=market)
    competitor_symbols = [symbol] + [peer for peer in peer_symbols if peer.upper() != symbol.upper()]
    competitor_df = rank_competitors(load_competitors(tuple(competitor_symbols), period), symbol)
    signal = build_signal(stock, indicators, news, risk_profile, benchmark, competitor_df)

    return {
        "symbol": symbol,
        "period": period,
        "interval": interval,
        "benchmark_symbol": benchmark_symbol,
        "risk_profile": risk_profile,
        "market": market,
        "bundle": bundle,
        "stock": stock,
        "indicators": indicators,
        "news": news,
        "benchmark": benchmark,
        "competitor_symbols": competitor_symbols,
        "competitor_df": competitor_df,
        "signal": signal,
    }


st.title("Pro AI stock market agent", anchor=False)
st.caption("Decision support with fundamentals, technicals, news, market-relative return, risk, and competitor comparison.")

with st.sidebar:
    st.header("Research setup")
    market = st.selectbox("Market", ["India", "USA"], index=0, key="market", on_change=reset_benchmark_for_market)
    period = st.selectbox("History window", ["6mo", "1y", "2y", "5y"], index=1, key="period")
    interval = st.selectbox("Candle interval", ["1d", "1wk"], index=0, key="interval")
    risk_profile = st.selectbox("Risk profile", ["Conservative", "Balanced", "Aggressive"], index=1, key="risk_profile")
    benchmark_symbol = st.text_input("Benchmark symbol", value=get_default_benchmark(market), key="benchmark_symbol")
    st.caption("India default: ^NSEI. USA default: ^GSPC.")

company = st.text_input(
    "Search company",
    placeholder="Example: TCS, Reliance, Apple, Microsoft",
    key="company_query",
)

if not company:
    st.info("Enter a company name to start a professional stock analysis.", icon=":material/search:")
    st.stop()

companies = search_company(company, market)
if not companies:
    st.error("No matching companies found.", icon=":material/error:")
    st.stop()

selected = st.selectbox("Select company", companies, key="selected_company")
symbol = selected.split("(")[-1].replace(")", "")

if st.session_state.last_symbol != symbol:
    st.session_state.last_symbol = symbol

st.caption("Competitors are selected automatically from the stock symbol and sector after analysis.")

analyze_clicked = st.button("Analyze stock", type="primary", icon=":material/analytics:")

if analyze_clicked:
    with st.status("Building professional research pack...", expanded=True) as status:
        st.write("Downloading company data")
        pack = build_research_pack(symbol, period, interval, benchmark_symbol, risk_profile, market)
        st.write("Comparing stock return vs market return")
        st.write("Analyzing competitors")
        st.write("Scoring decision quality")
        st.session_state.analysis = pack
        status.update(label="Research pack ready", state="complete", expanded=False)

analysis = st.session_state.analysis
if analysis is None:
    st.info("Click **Analyze stock** once. After that, you can switch filters/views without losing the report.", icon=":material/info:")
    st.stop()

if analysis["symbol"] != symbol:
    st.warning("You selected a different company. Click **Analyze stock** to generate a fresh report for it.", icon=":material/warning:")
    st.stop()

bundle = analysis["bundle"]
stock = analysis["stock"]
indicators = analysis["indicators"]
news = analysis["news"]
benchmark = analysis["benchmark"]
competitor_symbols = analysis["competitor_symbols"]
competitor_df = analysis["competitor_df"]
signal = analysis["signal"]

with st.container(horizontal=True):
    st.metric("Recommendation", signal["Recommendation"], border=True)
    st.metric("Composite score", f"{signal['Score']}/100", border=True)
    st.metric("Risk level", signal["Risk Level"], border=True)
    st.metric("Alpha vs market", fmt(benchmark.get("Alpha"), "%"), border=True)
    st.metric("Trend", indicators.get("Trend"), border=True)

st.caption("This app provides decision support only, not financial advice.")

if any(analysis[key] != value for key, value in {
    "period": period,
    "interval": interval,
    "benchmark_symbol": benchmark_symbol,
    "risk_profile": risk_profile,
    "market": market,
}.items()):
    st.warning("Setup changed after the last analysis. Click **Analyze stock** to refresh calculations with the new settings.", icon=":material/refresh:")

view = st.segmented_control(
    "Research view",
    ["Decision summary", "Return vs market", "Competitors", "Technicals", "Fundamentals", "News", "AI report"],
    default="Decision summary",
    key="research_view",
)

if view == "Decision summary":
    left, right = st.columns([1.2, 1])
    with left:
        with st.container(border=True):
            st.subheader("Decision snapshot")
            st.dataframe(build_snapshot_table(stock, indicators, signal, benchmark), hide_index=True)
    with right:
        with st.container(border=True):
            st.subheader("Score breakdown")
            score_rows = [{"Factor": key, "Score": value} for key, value in signal["Component Scores"].items()]
            st.bar_chart(score_rows, x="Factor", y="Score")

    with st.container(border=True):
        st.subheader("Action levels to watch")
        for point in build_watch_points(stock, indicators):
            st.markdown(f"- {point}")

elif view == "Return vs market":
    with st.container(border=True):
        st.subheader("Stock return vs market return")
        st.caption(f"Benchmark: {benchmark.get('Benchmark Symbol')}")
        st.dataframe(benchmark["Return Table"], hide_index=True)
        with st.container(horizontal=True):
            st.metric("Stock return", fmt(benchmark.get("Stock Return"), "%"), border=True)
            st.metric("Market return", fmt(benchmark.get("Market Return"), "%"), border=True)
            st.metric("Outperformance alpha", fmt(benchmark.get("Alpha"), "%"), border=True)
            st.metric("Beta vs market", fmt(benchmark.get("Beta vs Market")), border=True)
            st.metric("Correlation", fmt(benchmark.get("Correlation")), border=True)
        st.info(
            "Alpha shows how much the stock beat or lagged the market over the selected period. Positive alpha is good only if risk is acceptable.",
            icon=":material/info:",
        )

elif view == "Competitors":
    with st.container(border=True):
        st.subheader("Competitor comparison")
        st.caption(f"Loaded peer symbols: {', '.join(competitor_symbols)}")
        if competitor_df is None or competitor_df.empty or len(competitor_df) <= 1:
            st.warning(
                "Yahoo Finance did not return full peer details, but these competitors were selected automatically.",
                icon=":material/warning:",
            )
            st.dataframe(fallback_competitor_rows(competitor_symbols), hide_index=True)
        else:
            visible_competitors = competitor_df.drop(columns=["Selected"], errors="ignore")
            st.dataframe(visible_competitors, hide_index=True)
            selected_row = competitor_df[competitor_df["Selected"]]
            if not selected_row.empty:
                rank = int(selected_row.iloc[0]["Rank"])
                st.caption(f"{symbol} ranks #{rank} by model score among loaded peers.")

elif view == "Technicals":
    with st.container(border=True):
        st.subheader("Price chart")
        st.plotly_chart(get_chart(bundle["history"]), width="stretch")
    with st.container(horizontal=True):
        st.metric("RSI", fmt(indicators.get("RSI")), border=True)
        st.metric("MACD", fmt(indicators.get("MACD")), border=True)
        st.metric("ADX", fmt(indicators.get("ADX")), border=True)
        st.metric("Volatility", fmt(indicators.get("Annualized Volatility"), "%"), border=True)
        st.metric("Max drawdown", fmt(indicators.get("Max Drawdown"), "%"), border=True)

elif view == "Fundamentals":
    with st.container(border=True):
        st.subheader("Business and valuation")
        rows = [
            ("Company", stock.get("Company")),
            ("Sector", stock.get("Sector")),
            ("Industry", stock.get("Industry")),
            ("Market cap", stock.get("Market Cap")),
            ("Enterprise value", stock.get("Enterprise Value")),
            ("PE ratio", stock.get("PE Ratio")),
            ("Forward PE", stock.get("Forward PE")),
            ("PEG ratio", stock.get("PEG Ratio")),
            ("EPS", stock.get("EPS")),
            ("Revenue growth", metric_delta((stock.get("Revenue Growth") or 0) * 100) if stock.get("Revenue Growth") is not None else "N/A"),
            ("Earnings growth", metric_delta((stock.get("Earnings Growth") or 0) * 100) if stock.get("Earnings Growth") is not None else "N/A"),
            ("Profit margin", metric_delta((stock.get("Profit Margins") or 0) * 100) if stock.get("Profit Margins") is not None else "N/A"),
            ("Return on equity", metric_delta((stock.get("Return On Equity") or 0) * 100) if stock.get("Return On Equity") is not None else "N/A"),
            ("Debt to equity", stock.get("Debt To Equity")),
            ("Beta", stock.get("Beta")),
        ]
        st.dataframe({"Metric": [row[0] for row in rows], "Value": [row[1] for row in rows]}, hide_index=True)
        if stock.get("Summary"):
            st.markdown("**Business summary**")
            st.write(stock["Summary"])

elif view == "News":
    with st.container(border=True):
        st.subheader("Latest news")
        if not news:
            st.info("No recent news available.", icon=":material/article:")
        for article in news:
            st.markdown(f"**{article['title']}**")
            st.write(article["summary"])
            st.caption(f"{article['publisher']} | {article['published']}")
            if article["link"]:
                st.link_button("Read full article", article["link"], icon=":material/open_in_new:")
    with st.container(border=True):
        st.subheader("AI news sentiment")
        with st.spinner("Analyzing news..."):
            st.markdown(load_news_report(news))

elif view == "AI report":
    with st.container(border=True):
        st.subheader("Expert AI stock analysis")
        with st.spinner("Generating expert report..."):
            report = analyze_stock(stock, indicators, news, signal, benchmark, competitor_df)
        st.markdown(report)
