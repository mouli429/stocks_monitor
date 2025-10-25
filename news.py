from __future__ import annotations

from typing import Dict, List, Tuple
import time
import re

import feedparser

# Sentiment (VADER)
try:
    from nltk.sentiment import SentimentIntensityAnalyzer
    _SIA = None
    def _get_sia():
        global _SIA
        if _SIA is None:
            try:
                _SIA = SentimentIntensityAnalyzer()
            except Exception:
                # Lazy download of vader_lexicon if missing
                import nltk
                nltk.download('vader_lexicon')
                _SIA = SentimentIntensityAnalyzer()
        return _SIA
except Exception:
    _SIA = None
    def _get_sia():
        return None

# Simple in-memory cache { key -> (timestamp, data) }
_CACHE: dict[str, tuple[int, dict]] = {}


def _cache_get(key: str, ttl: int) -> dict | None:
    now = int(time.time())
    item = _CACHE.get(key)
    if not item:
        return None
    ts, data = item
    if now - ts <= ttl:
        return data
    return None


def _cache_set(key: str, data: dict) -> None:
    _CACHE[key] = (int(time.time()), data)


_GOOGLE_NEWS_RSS = "https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"


def fetch_news_and_sentiment(query: str, max_items: int = 8, ttl_seconds: int = 300) -> dict:
    """
    Return dict: { items: [{title, link, published}], sentiment: {compound, pos, neu, neg} }
    """
    key = f"news:{query}:{max_items}"
    cached = _cache_get(key, ttl_seconds)
    if cached:
        return cached

    url = _GOOGLE_NEWS_RSS.format(query=re.sub(r"\s+", "+", query.strip()))
    feed = feedparser.parse(url)
    items: List[dict] = []
    for e in feed.entries[:max_items]:
        items.append({
            'title': e.get('title', ''),
            'link': e.get('link', ''),
            'published': e.get('published', ''),
        })

    sia = _get_sia()
    scores = {'compound': 0.0, 'pos': 0.0, 'neu': 0.0, 'neg': 0.0}
    if sia and items:
        n = 0
        for it in items:
            s = sia.polarity_scores(it['title'])
            scores['compound'] += s['compound']
            scores['pos'] += s['pos']
            scores['neu'] += s['neu']
            scores['neg'] += s['neg']
            n += 1
        if n:
            for k in scores:
                scores[k] /= n

    data = {'items': items, 'sentiment': scores}
    _cache_set(key, data)
    return data
