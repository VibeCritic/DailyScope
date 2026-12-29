"""RSS/Atom news crawler with full-text extraction for Taiwan media sources."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from .base import FeedCache, FeedItem, fetch, parse_feed, strip_html

logger = logging.getLogger("dailyscope")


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
    published_raw: str = ""


@dataclass
class SourceResult:
    """Per-source crawl outcome."""

    source_code: str
    source_name: str
    status: str  # "ok", "no_coverage", "error", "not_modified", "disabled"
    article_count: int = 0
    error: str = ""


def fetch_feed_items(source: RSSSource, cache: FeedCache | None = None) -> list[FeedItem] | None:
    """Fetch and parse a feed. Returns None on 304 Not Modified."""
    extra = cache.headers_for(source.feed_url) if cache else {}
    resp = fetch(source.feed_url, extra_headers=extra or None, allow_304=bool(cache))
    if resp.status_code == 304:
        if cache:
            cache.record_ok(source.feed_url, resp)
        return None
    if cache:
        cache.record_ok(source.feed_url, resp)
    return parse_feed(resp.content)


def fetch_article_content(source: RSSSource, item: FeedItem) -> Article:
    content = ""
    if source.extractor:
        try:
            resp = fetch(item.link, retries=2)
            resp.encoding = resp.apparent_encoding or "utf-8"
            soup = BeautifulSoup(resp.text, "lxml")
            content = source.extractor(soup)
            if not content:
                logger.debug("[%s] extractor returned empty for %s, using RSS summary", source.code, item.link)
        except requests.RequestException:
            logger.debug("[%s] full-text fetch failed for %s, using RSS summary", source.code, item.link)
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
        published_raw=item.published_raw,
    )


def crawl_rss(
    sources: list[RSSSource] | list[str] | None = None,
    limit: int = 15,
    delay: float = 1.0,
    fetch_content: bool = True,
    cache: FeedCache | None = None,
) -> tuple[list[Article], list[SourceResult]]:
    if sources and isinstance(sources[0], str):
        code_set = set(sources)
        sources = [s for s in TAIWAN_SOURCES if s.code in code_set]
    sources = sources or TAIWAN_SOURCES
    all_articles: list[Article] = []
    source_results: list[SourceResult] = []

    for source in sources:
        if cache and cache.is_disabled(source.feed_url):
            reason = cache.disabled_reason(source.feed_url)
            print(f"  [{source.code}] Skipped (disabled: {reason})")
            source_results.append(SourceResult(source.code, source.name, "disabled", error=reason))
            continue

        print(f"  [{source.code}] Fetching {source.name}...")
        try:
            items = fetch_feed_items(source, cache=cache)
        except Exception as exc:
            print(f"  [{source.code}] Feed failed: {exc}")
            status_code = getattr(getattr(exc, "response", None), "status_code", None)
            if cache:
                cache.record_failure(source.feed_url, status_code, str(exc))
            source_results.append(SourceResult(source.code, source.name, "error", error=str(exc)))
            continue

        if items is None:
            print(f"  [{source.code}] Not modified (304)")
            source_results.append(SourceResult(source.code, source.name, "not_modified"))
            continue

        items = items[:limit]
        if not items:
            print(f"  [{source.code}] No articles (feed responded but empty)")
            source_results.append(SourceResult(source.code, source.name, "no_coverage"))
            continue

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
                    published_raw=item.published_raw,
                )
            all_articles.append(article)

        source_results.append(SourceResult(source.code, source.name, "ok", article_count=len(items)))
        print(f"  [{source.code}] Got {len(items)} articles")

    if cache:
        cache.save()

    return all_articles, source_results
