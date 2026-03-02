from datetime import datetime, timedelta

import streamlit as st
import yfinance as yf

try:
    import finnhub
except ImportError:
    finnhub = None


@st.cache_data(ttl=600, show_spinner=False)
def get_news(ticker: str, finnhub_api_key: str | None = None) -> list[dict]:
    """Fetch news articles from yfinance and optionally Finnhub, deduplicated."""
    articles = []

    articles.extend(_fetch_yfinance_news(ticker))

    if finnhub_api_key and finnhub is not None:
        articles.extend(_fetch_finnhub_news(ticker, finnhub_api_key))

    articles = _deduplicate(articles)
    articles.sort(key=lambda a: a.get("date", ""), reverse=True)
    return articles[:20]


def _fetch_yfinance_news(ticker: str) -> list[dict]:
    results = []
    try:
        stock = yf.Ticker(ticker)
        news = stock.news or []
        for item in news:
            content = item.get("content", item) if isinstance(item, dict) else {}
            if not isinstance(content, dict):
                content = item if isinstance(item, dict) else {}

            title = (
                content.get("title")
                or item.get("title", "")
            )
            link = (
                content.get("canonicalUrl", {}).get("url")
                or content.get("url")
                or item.get("link")
                or item.get("url", "")
            )
            provider = ""
            if content.get("provider"):
                prov = content["provider"]
                provider = prov.get("displayName", "") if isinstance(prov, dict) else str(prov)
            elif item.get("publisher"):
                provider = item["publisher"]

            pub_date = ""
            pub_time = content.get("pubDate") or item.get("providerPublishTime")
            if pub_time:
                try:
                    if isinstance(pub_time, (int, float)):
                        pub_date = datetime.fromtimestamp(pub_time).strftime("%Y-%m-%d %H:%M")
                    else:
                        pub_date = str(pub_time)[:16]
                except (ValueError, OSError):
                    pub_date = str(pub_time)[:16]

            if title:
                results.append({
                    "title": title,
                    "url": link,
                    "source": provider,
                    "date": pub_date,
                })
    except Exception:
        pass
    return results


def _fetch_finnhub_news(ticker: str, api_key: str) -> list[dict]:
    results = []
    try:
        client = finnhub.Client(api_key=api_key)
        end = datetime.now()
        start = end - timedelta(days=30)
        news = client.company_news(
            ticker.upper(),
            _from=start.strftime("%Y-%m-%d"),
            to=end.strftime("%Y-%m-%d"),
        )
        for item in (news or []):
            title = item.get("headline", "")
            if title:
                pub_date = ""
                ts = item.get("datetime")
                if ts:
                    try:
                        pub_date = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
                    except (ValueError, OSError):
                        pass
                results.append({
                    "title": title,
                    "url": item.get("url", ""),
                    "source": item.get("source", ""),
                    "date": pub_date,
                })
    except Exception:
        pass
    return results


def _deduplicate(articles: list[dict]) -> list[dict]:
    """Remove duplicate articles based on normalized title similarity."""
    seen_titles: set[str] = set()
    unique = []
    for article in articles:
        normalized = article["title"].lower().strip()
        if normalized not in seen_titles:
            seen_titles.add(normalized)
            unique.append(article)
    return unique
