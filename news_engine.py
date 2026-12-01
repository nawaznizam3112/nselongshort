from urllib.parse import quote
import feedparser
import requests
import config

def fetch_stock_news(symbol: str, limit: int = 5) -> list[str]:
    headlines = []

    # 1. Try NewsAPI if configured
    if config.NEWSAPI_KEY:
        try:
            url = (
                f"https://newsapi.org/v2/everything?q={quote(symbol + ' NSE stock')}"
                f"&language=en&sortBy=publishedAt&pageSize={limit}&apiKey={config.NEWSAPI_KEY}"
            )
            resp = requests.get(url, timeout=8)
            if resp.status_code == 200:
                articles = resp.json().get("articles", [])
                for art in articles[:limit]:
                    if art.get("title"):
                        headlines.append(art["title"])
                if headlines:
                    return headlines
        except Exception:
            pass

    # 2. Free Google News India RSS Fallback
    try:
        rss_url = f"https://news.google.com/rss/search?q={quote(symbol + ' NSE share news')}&hl=en-IN&gl=IN&ceid=IN:en"
        feed = feedparser.parse(rss_url)
        for entry in feed.entries[:limit]:
            headlines.append(entry.title)
    except Exception:
        pass

    return headlines
