from google import genai

from config import GEMINI_API_KEY


def _get_client():
    if not GEMINI_API_KEY:
        return None
    try:
        return genai.Client(api_key=GEMINI_API_KEY)
    except Exception:
        return None


def analyze_news(news):
    if not news:
        return "No recent news available for analysis."

    client = _get_client()
    if client is None:
        return "AI news analysis is unavailable because GEMINI_API_KEY is not configured in Streamlit secrets."

    news_text = ""
    for i, article in enumerate(news[:10], start=1):
        news_text += f"""
News {i}

Headline:
{article['title']}

Summary:
{article.get('summary', 'No summary available.')}

Publisher:
{article['publisher']}

Published:
{article['published']}

----------------------------------------
"""

    prompt = f"""
You are a professional Stock Market News Analyst.

Below are the latest news articles about a company.

{news_text}

Analyze ALL the news together.

Prepare the report in the following format.

# Overall News Sentiment
Choose ONLY one: Positive, Neutral, Negative

# Sentiment Score
Give score out of 100.

# Overall Summary
Summarize all important news in simple language.

# Positive Developments
Mention all positive news.

# Negative Developments
Mention all negative news.

# Opportunities for Investors
Explain possible opportunities.

# Risks for Investors
Explain possible risks.

# Expected Short-Term Impact
1-4 weeks.

# Expected Long-Term Impact
1-5 years.

# Final Investor Opinion
Should investors feel Bullish, Neutral, or Bearish? Explain why.

Keep the report professional but easy to understand.
"""

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt,
        )
        return response.text
    except Exception as exc:
        return f"""
AI news analysis is currently unavailable.

Reason: {exc}
"""
