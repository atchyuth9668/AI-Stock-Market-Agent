# Pro AI Stock Market Agent

A Streamlit-based AI stock research dashboard for India and USA markets. It combines Yahoo Finance market data, technical indicators, fundamentals, news sentiment, market benchmark comparison, competitor analysis, and Gemini AI-generated investment reports.

## Live Demo

Open the deployed webpage at [aistockmarket9668.streamlit.app](https://aistockmarket9668.streamlit.app/).

## Features

- India and USA stock search
- Real-time stock data from Yahoo Finance
- Technical indicators: RSI, MACD, SMA, EMA, ADX, ATR, Bollinger Bands
- Stock return vs market return comparison
- Alpha, beta, volatility, and drawdown analysis
- Automatic India/USA competitor selection
- Peer comparison with scoring and ranking
- Fundamental analysis: PE, EPS, growth, margins, ROE, debt/equity
- Latest news and AI sentiment analysis
- Gemini AI-powered professional stock reports
- Streamlit dashboard with decision-focused views

## Setup

1. Create and activate a Python virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and add your Gemini API key:

```bash
GEMINI_API_KEY=your_gemini_api_key_here
```

4. Run the app:

```bash
streamlit run streamlit_app.py
```

For a local run, open [http://localhost:8501](http://localhost:8501).

## Disclaimer

This project is for educational and decision-support purposes only. It is not financial advice. Always verify data and consult a qualified financial advisor before investing.
