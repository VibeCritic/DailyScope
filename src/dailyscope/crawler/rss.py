"""RSS/Atom news crawler with full-text extraction for Taiwan media sources."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from .base import FeedItem, fetch, parse_feed, strip_html


@dataclass
class RSSSource:
    code: str
    name: str
    feed_url: str
    feed_type: str = "rss2"
    extractor: Callable[[BeautifulSoup], str] | None = None


# ---------------------------------------------------------------------------
# Full-text extractors per source
# ---------------------------------------------------------------------------

def _extract_cna(soup: BeautifulSoup) -> str:
    container = soup.select_one("div.paragraph")
    if not container:
        return ""
    return "\n\n".join(
        p.get_text(strip=True) for p in container.find_all("p", recursive=False) if p.get_text(strip=True)
    )


def _extract_ltn(soup: BeautifulSoup) -> str:
    container = soup.select_one("div.text.boxTitle.boxText")
    if not container:
        return ""
    paragraphs = []
    for p in container.find_all("p"):
        if p.find_parent("div", class_="photo"):
            continue
        classes = p.get("class") or []
        if "before_ir" in classes or "after_ir" in classes:
            continue
        text = p.get_text(strip=True)
        if text:
            paragraphs.append(text)
    return "\n\n".join(paragraphs)


def _extract_pts(soup: BeautifulSoup) -> str:
    container = soup.select_one("div.post-article")
    if not container:
        return ""
    return "\n\n".join(
        p.get_text(strip=True) for p in container.find_all("p") if p.get_text(strip=True)
    )


def _extract_udn(soup: BeautifulSoup) -> str:
    container = soup.select_one("article.article-content__editor")
    if not container:
        return ""
    return "\n\n".join(
        p.get_text(strip=True) for p in container.find_all("p") if p.get_text(strip=True)
    )


def _extract_ettoday(soup: BeautifulSoup) -> str:
    container = soup.select_one("div.story")
    if not container:
        return ""
    return "\n\n".join(
        p.get_text(strip=True) for p in container.find_all("p") if p.get_text(strip=True)
    )


def _extract_chinatimes(soup: BeautifulSoup) -> str:
    container = soup.select_one("div.article-body")
    if not container:
        return ""
    return "\n\n".join(
        p.get_text(strip=True) for p in container.find_all("p") if p.get_text(strip=True)
    )


def _extract_tvbs(soup: BeautifulSoup) -> str:
    container = soup.select_one("div.article_content")
    if not container:
        return ""
    return "\n\n".join(
        p.get_text(strip=True) for p in container.find_all("p") if p.get_text(strip=True)
    )


def _extract_setn(soup: BeautifulSoup) -> str:
    container = soup.select_one("article#Content1")
    if not container:
        container = soup.select_one("div.Content2")
    if not container:
        return ""
    return "\n\n".join(
        p.get_text(strip=True) for p in container.find_all("p") if p.get_text(strip=True)
    )


def _extract_storm(soup: BeautifulSoup) -> str:
    container = soup.select_one("div.article_content_inner")
    if not container:
        return ""
    return "\n\n".join(
        p.get_text(strip=True) for p in container.find_all("p") if p.get_text(strip=True)
    )


def _extract_tnl(soup: BeautifulSoup) -> str:
    container = soup.select_one("div.article-body")
    if not container:
        return ""
    return "\n\n".join(
        p.get_text(strip=True) for p in container.find_all("p") if p.get_text(strip=True)
    )


def _extract_technews(soup: BeautifulSoup) -> str:
    container = soup.select_one("div.indent")
    if not container:
        return ""
    return "\n\n".join(
        p.get_text(strip=True) for p in container.find_all("p") if p.get_text(strip=True)
    )


# ---------------------------------------------------------------------------
# Source registry — 13 Taiwan news sources
# ---------------------------------------------------------------------------

TAIWAN_SOURCES: list[RSSSource] = [
    RSSSource("cna", "中央社 CNA", "https://feeds.feedburner.com/rsscna/politics", "rss2", _extract_cna),
    RSSSource("ltn", "自由時報 LTN", "https://news.ltn.com.tw/rss/all.xml", "rss2", _extract_ltn),
    RSSSource("pts", "公視新聞 PTS", "https://news.pts.org.tw/xml/newsfeed.xml", "atom", _extract_pts),
    RSSSource("udn", "聯合新聞網 UDN", "https://udn.com/rssfeed/news/1/1", "rss2", _extract_udn),
    RSSSource("ettoday", "ETtoday", "https://feeds.feedburner.com/ettoday/health", "rss2", _extract_ettoday),
    RSSSource(
        "chinatimes", "中時電子報",
        "https://www.chinatimes.com/rss/realtimenews.xml", "rss2", _extract_chinatimes,
    ),
    RSSSource("tvbs", "TVBS", "https://news.tvbs.com.tw/rss/realtime.xml", "rss2", _extract_tvbs),
    RSSSource("setn", "三立新聞 SETN", "https://www.setn.com/rss/newarticle.aspx", "rss2", _extract_setn),
    RSSSource("storm", "風傳媒 Storm", "https://www.storm.mg/feeds/rss/all", "rss2", _extract_storm),
    RSSSource("tnl", "關鍵評論網 TNL", "https://feeds.feedburner.com/TheNewsLens", "rss2", _extract_tnl),
    RSSSource("technews", "科技新報 TechNews", "https://feeds.feedburner.com/technews/NeoO", "rss2", _extract_technews),
    RSSSource(
        "cna_world", "中央社國際 CNA Intl",
        "https://feeds.feedburner.com/rsscna/international", "rss2", _extract_cna,
    ),
    RSSSource("ltn_tech", "自由時報科技 LTN Tech", "https://news.ltn.com.tw/rss/technology.xml", "rss2", _extract_ltn),
]

SOURCES_BY_CODE = {s.code: s for s in TAIWAN_SOURCES}


# ---------------------------------------------------------------------------
# Crawler logic
# ---------------------------------------------------------------------------

@dataclass
class Article:
    title: str
    link: str
    source: str
    source_code: str
    published: datetime | None
    content: str
    summary: str = ""


def fetch_feed_items(source: RSSSource) -> list[FeedItem]:
    resp = fetch(source.feed_url)
    return parse_feed(resp.content)


def fetch_article_content(source: RSSSource, item: FeedItem) -> Article:
    content = ""
    if source.extractor:
        try:
            resp = fetch(item.link, retries=2)
            resp.encoding = resp.apparent_encoding or "utf-8"
            soup = BeautifulSoup(resp.text, "lxml")
            content = source.extractor(soup)
        except requests.RequestException:
            pass
    if not content:
        content = strip_html(item.summary)
    return Article(
        title=item.title,
        link=item.link,
        source=source.name,
        source_code=source.code,
        published=item.published,
        content=content,
        summary=strip_html(item.summary),
    )


def crawl_rss(
    sources: list[RSSSource] | list[str] | None = None,
    limit: int = 15,
    delay: float = 1.0,
    fetch_content: bool = True,
) -> list[Article]:
    if sources and isinstance(sources[0], str):
        code_set = set(sources)
        sources = [s for s in TAIWAN_SOURCES if s.code in code_set]
    sources = sources or TAIWAN_SOURCES
    all_articles: list[Article] = []

    for source in sources:
        print(f"  [{source.code}] Fetching {source.name}...")
        try:
            items = fetch_feed_items(source)
        except Exception as exc:
            print(f"  [{source.code}] Feed failed: {exc}")
            continue

        items = items[:limit]
        for item in items:
            if fetch_content:
                article = fetch_article_content(source, item)
                time.sleep(delay)
            else:
                article = Article(
                    title=item.title,
                    link=item.link,
                    source=source.name,
                    source_code=source.code,
                    published=item.published,
                    content=strip_html(item.summary),
                    summary=strip_html(item.summary),
                )
            all_articles.append(article)

        print(f"  [{source.code}] Got {len(items)} articles")

    return all_articles
