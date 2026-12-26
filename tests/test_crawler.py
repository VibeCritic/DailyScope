"""Fixture-based tests for RSS/Atom parsing, full-text extraction, and feed caching."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from bs4 import BeautifulSoup

from dailyscope.crawler.base import FeedCache, FeedItem, parse_feed
from dailyscope.crawler.rss import (
    RSSSource,
    _extract_cna,
    crawl_rss,
    fetch_article_content,
)

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_rss_fixture():
    xml = (FIXTURES / "sample_rss.xml").read_bytes()
    items = parse_feed(xml)
    assert len(items) == 3
    assert items[0].title == "台積電宣布 2 奈米製程量產提前"
    assert items[0].link == "https://example.com/article/tsmc-2nm"
    assert items[0].published is not None
    assert items[0].published_raw != ""


def test_parse_rss_dates():
    xml = (FIXTURES / "sample_rss.xml").read_bytes()
    items = parse_feed(xml)
    first = items[0]
    assert first.published_raw == "Thu, 26 Dec 2026 08:00:00 +0800"
    assert first.published.year == 2026
    assert first.published.month == 12
    assert first.published.day == 26


def test_parse_atom_fixture():
    xml = (FIXTURES / "sample_atom.xml").read_bytes()
    items = parse_feed(xml)
    assert len(items) == 2
    assert items[0].title == "公視獨家報導：再生能源政策"
    assert items[0].link == "https://example.com/atom/renewable"
    assert items[0].published is not None
    assert items[1].published_raw == "2026-12-25T23:15:00+08:00"


def test_extractor_with_fixture():
    html = (FIXTURES / "sample_article.html").read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "lxml")
    content = _extract_cna(soup)
    assert "台積電" in content
    assert "量產標準" in content
    assert "領先地位" in content


def test_extractor_fallback_to_summary():
    """When the extractor returns empty, article should use RSS summary."""
    source = RSSSource("test", "Test", "https://example.com/feed", "rss2", lambda soup: "")
    item = FeedItem(
        title="Test Article",
        link="https://example.com/1",
        summary="<p>This is the RSS summary.</p>",
    )
    with patch("dailyscope.crawler.rss.fetch") as mock_fetch:
        mock_resp = MagicMock()
        mock_resp.text = "<html><body></body></html>"
        mock_resp.apparent_encoding = "utf-8"
        mock_fetch.return_value = mock_resp
        article = fetch_article_content(source, item)
    assert article.content == "This is the RSS summary."


def test_extractor_exception_fallback():
    """When full-text fetch raises, article should use RSS summary."""
    source = RSSSource("test", "Test", "https://example.com/feed", "rss2", _extract_cna)
    item = FeedItem(
        title="Test Article",
        link="https://example.com/1",
        summary="Fallback summary content",
    )
    import requests
    with patch("dailyscope.crawler.rss.fetch", side_effect=requests.RequestException("timeout")):
        article = fetch_article_content(source, item)
    assert article.content == "Fallback summary content"


def test_source_result_no_coverage():
    """When a feed returns zero items, status should be no_coverage."""
    source = RSSSource("empty", "Empty Source", "https://example.com/empty", "rss2")
    empty_xml = b'<?xml version="1.0"?><rss version="2.0"><channel><title>Empty</title></channel></rss>'

    with patch("dailyscope.crawler.rss.fetch") as mock_fetch:
        mock_resp = MagicMock()
        mock_resp.content = empty_xml
        mock_resp.headers = {}
        mock_fetch.return_value = mock_resp
        articles, results = crawl_rss(sources=[source], fetch_content=False)

    assert len(articles) == 0
    assert len(results) == 1
    assert results[0].status == "no_coverage"
    assert results[0].source_code == "empty"


def test_source_result_error():
    """When a feed fetch fails, status should be error."""
    source = RSSSource("broken", "Broken Source", "https://example.com/broken", "rss2")

    import requests
    with patch("dailyscope.crawler.rss.fetch_feed_items", side_effect=requests.RequestException("403")):
        articles, results = crawl_rss(sources=[source], fetch_content=False)

    assert len(articles) == 0
    assert len(results) == 1
    assert results[0].status == "error"
    assert "403" in results[0].error


def test_source_result_ok():
    """When a feed returns items, status should be ok with count."""
    source = RSSSource("test", "Test Source", "https://example.com/feed", "rss2")
    xml = (FIXTURES / "sample_rss.xml").read_bytes()

    with patch("dailyscope.crawler.rss.fetch") as mock_fetch:
        mock_resp = MagicMock()
        mock_resp.content = xml
        mock_resp.headers = {}
        mock_fetch.return_value = mock_resp
        articles, results = crawl_rss(sources=[source], fetch_content=False)

    assert len(articles) == 3
    assert len(results) == 1
    assert results[0].status == "ok"
    assert results[0].article_count == 3


def test_feed_cache(tmp_path):
    cache = FeedCache(tmp_path / "cache.json")
    assert cache.headers_for("https://example.com") == {}

    mock_resp = MagicMock()
    mock_resp.headers = {"ETag": '"abc123"', "Last-Modified": "Thu, 26 Dec 2026 00:00:00 GMT"}
    cache.update("https://example.com", mock_resp)
    cache.save()

    cache2 = FeedCache(tmp_path / "cache.json")
    h = cache2.headers_for("https://example.com")
    assert h["If-None-Match"] == '"abc123"'
    assert h["If-Modified-Since"] == "Thu, 26 Dec 2026 00:00:00 GMT"


def test_published_raw_preserved():
    """Article should carry the raw date string from the feed."""
    source = RSSSource("test", "Test", "https://example.com/feed", "rss2")
    item = FeedItem(
        title="Test",
        link="https://example.com/1",
        published_raw="Thu, 26 Dec 2026 08:00:00 +0800",
        published=datetime(2026, 12, 26, 0, 0, 0, tzinfo=timezone.utc),
    )
    with patch("dailyscope.crawler.rss.fetch") as mock_fetch:
        mock_resp = MagicMock()
        mock_resp.text = "<html><body></body></html>"
        mock_resp.apparent_encoding = "utf-8"
        mock_fetch.return_value = mock_resp
        article = fetch_article_content(source, item)
    assert article.published_raw == "Thu, 26 Dec 2026 08:00:00 +0800"
