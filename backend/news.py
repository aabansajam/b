"""RSS-based news aggregation for Indian + world markets."""
import time
import feedparser
from typing import List, Optional
from datetime import datetime, timezone
import re

FEEDS = [
    ("Moneycontrol", "https://www.moneycontrol.com/rss/business.xml", "india"),
    ("Economic Times", "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms", "india"),
    ("Livemint", "https://www.livemint.com/rss/markets", "india"),
    ("Business Standard", "https://www.business-standard.com/rss/markets-106.rss", "india"),
    ("Reuters Business", "https://feeds.reuters.com/reuters/businessNews", "world"),
    ("CNBC World", "https://www.cnbc.com/id/100727362/device/rss/rss.html", "world"),
    ("BBC Business", "http://feeds.bbci.co.uk/news/business/rss.xml", "world"),
]

_CACHE = {"t": 0, "items": []}
_TTL = 60  # seconds


def _strip_html(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s or "").strip()


def fetch_news(limit: int = 60, region: Optional[str] = None) -> List[dict]:
    now = time.time()
    if _CACHE["items"] and now - _CACHE["t"] < _TTL:
        items = _CACHE["items"]
    else:
        items = []
        for source, url, reg in FEEDS:
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries[:15]:
                    pub = entry.get("published_parsed") or entry.get("updated_parsed")
                    if pub:
                        ts = datetime(*pub[:6], tzinfo=timezone.utc).isoformat()
                    else:
                        ts = datetime.now(timezone.utc).isoformat()
                    items.append({
                        "id": entry.get("id") or entry.get("link"),
                        "title": _strip_html(entry.get("title", "")),
                        "summary": _strip_html(entry.get("summary", ""))[:280],
                        "link": entry.get("link"),
                        "source": source,
                        "region": reg,
                        "published": ts,
                    })
            except Exception:
                continue
        # Sort by published desc
        items.sort(key=lambda x: x["published"], reverse=True)
        _CACHE["items"] = items
        _CACHE["t"] = now

    if region:
        items = [i for i in items if i["region"] == region]
    return items[:limit]


def fetch_news_for_query(query: str, limit: int = 20) -> List[dict]:
    q = query.lower()
    all_items = fetch_news(limit=200)
    matches = [i for i in all_items if q in i["title"].lower() or q in (i.get("summary") or "").lower()]
    return matches[:limit]
