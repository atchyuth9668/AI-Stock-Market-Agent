from datetime import datetime


def get_news(bundle):
    """
    Extract latest news from the downloaded bundle.

    Parameters:
        bundle (dict): Data returned by get_stock_bundle()

    Returns:
        list: List of news articles
    """

    news = bundle.get("news", [])

    articles = []

    for item in news[:10]:

        content = item.get("content", {})

        provider = content.get("provider") or {}

        click = content.get("clickThroughUrl") or {}

        canonical = content.get("canonicalUrl") or {}

        pub = content.get("pubDate")

        if pub:
            try:
                pub = datetime.fromisoformat(
                    pub.replace("Z", "+00:00")
                ).strftime("%d-%b-%Y %H:%M")
            except Exception:
                pass

        link = click.get("url") or canonical.get("url")

        articles.append({
            "title": content.get("title", "No Title"),
            "summary": content.get("summary", "No summary available."),
            "publisher": provider.get("displayName", "Unknown"),
            "published": pub or "Unknown",
            "link": link
        })

    return articles