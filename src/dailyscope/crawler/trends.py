"""Google Trends crawler — daily trending searches for Taiwan."""

from __future__ import annotations

import random
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Optional

import requests

from .base import fetch

FEED_URL_TEMPLATE = "https://trends.google.com/trending/rss?geo={geo}"
SUGGEST_URL = "https://suggestqueries.google.com/complete/search"
TREND_NS = {"ht": "https://trends.google.com/trending/rss"}


@dataclass
class NewsRef:
    title: str
    source: str
    url: str


@dataclass
class TrendItem:
    keyword: str
    approx_traffic: str
    published: Optional[datetime]
    news_refs: list[NewsRef] = field(default_factory=list)
    related_terms: list[str] = field(default_factory=list)


def _parse_trends_feed(xml_bytes: bytes) -> list[TrendItem]:
    root = ET.fromstring(xml_bytes)
    trends = []
    for item in root.iter("item"):
        keyword = (item.findtext("title") or "").strip()
        if not keyword:
            continue
        traffic = (item.findtext("ht:approx_traffic", default="", namespaces=TREND_NS) or "").strip()
        pub_raw = (item.findtext("pubDate") or "").strip()
        published = None
        if pub_raw:
            try:
                published = parsedate_to_datetime(pub_raw)
            except (TypeError, ValueError):
                pass

        news_refs = []
        for news in item.findall("ht:news_item", TREND_NS):
            n_title = (news.findtext("ht:news_item_title", default="", namespaces=TREND_NS) or "").strip()
            n_url = (news.findtext("ht:news_item_url", default="", namespaces=TREND_NS) or "").strip()
            n_source = (news.findtext("ht:news_item_source", default="", namespaces=TREND_NS) or "").strip()
            if n_title and n_url:
                news_refs.append(NewsRef(title=n_title, source=n_source, url=n_url))

        trends.append(TrendItem(keyword=keyword, approx_traffic=traffic, published=published, news_refs=news_refs))
    return trends


def _fetch_related_terms(keyword: str, hl: str = "zh-TW", gl: str = "TW") -> list[str]:
    params = {"client": "firefox", "hl": hl, "gl": gl, "q": keyword}
    backoff = 5.0
    for attempt in range(4):
        try:
            resp = requests.get(SUGGEST_URL, params=params, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        except requests.RequestException:
            return []
        if resp.status_code == 429:
            if attempt == 3:
                return []
            time.sleep(backoff)
            backoff *= 2
            continue
        if resp.status_code != 200:
            return []
        data = resp.json()
        suggestions = data[1] if len(data) > 1 else []
        return [s.strip() for s in suggestions if s.strip() and s.strip() != keyword.strip()]
    return []


def crawl_trends(
    geo: str = "TW",
    limit: int = 20,
    fetch_related: bool = True,
    delay: float = 2.0,
) -> list[TrendItem]:
    print(f"  [trends] Fetching Google Trends RSS (geo={geo})...")
    url = FEED_URL_TEMPLATE.format(geo=geo)
    try:
        resp = fetch(url)
        trends = _parse_trends_feed(resp.content)
    except Exception as exc:
        print(f"  [trends] Failed: {exc}")
        return []

    if limit:
        trends = trends[:limit]

    if fetch_related:
        for trend in trends:
            try:
                trend.related_terms = _fetch_related_terms(trend.keyword, gl=geo)
            except Exception:
                pass
            time.sleep(delay + random.uniform(0, 1.0))

    print(f"  [trends] Got {len(trends)} trending keywords")
    return trends
