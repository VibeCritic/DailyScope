"""Shared HTTP utilities and feed parsing for all crawlers."""

from __future__ import annotations

import hashlib
import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Optional

import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
}
DEFAULT_TIMEOUT = 15

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "rss1": "http://purl.org/rss/1.0/",
    "dc": "http://purl.org/dc/elements/1.1/",
    "media": "http://search.yahoo.com/mrss/",
    "ht": "https://trends.google.com/trending/rss",
}


@dataclass
class FeedItem:
    title: str
    link: str
    published: Optional[datetime] = None
    summary: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def uid(self) -> str:
        return hashlib.md5(self.link.encode("utf-8")).hexdigest()[:12]


def fetch(
    url: str,
    timeout: int = DEFAULT_TIMEOUT,
    retries: int = 3,
    backoff: float = 4.0,
    extra_headers: dict | None = None,
    cookies: dict | None = None,
) -> requests.Response:
    headers = dict(HEADERS)
    if extra_headers:
        headers.update(extra_headers)

    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            resp = requests.get(url, headers=headers, timeout=timeout, cookies=cookies)
            if resp.status_code in (429, 503) and attempt < retries - 1:
                time.sleep(_retry_delay(resp, backoff, attempt))
                continue
            resp.raise_for_status()
            return resp
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(backoff * (2**attempt))
    raise last_exc or RuntimeError(f"Fetch failed: {url}")


def _retry_delay(resp: requests.Response, backoff: float, attempt: int) -> float:
    for header in ("Retry-After", "x-ratelimit-reset"):
        raw = resp.headers.get(header)
        if not raw:
            continue
        try:
            wait = float(raw)
        except ValueError:
            continue
        if 0 < wait <= 300:
            return wait + 2
    return backoff * (2**attempt)


def _parse_date(raw: str) -> Optional[datetime]:
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        pass
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def _text(el: Optional[ET.Element]) -> str:
    return (el.text or "").strip() if el is not None else ""


def _find_text(parent: ET.Element, tag: str) -> str:
    for candidate in (tag, f"{{{NS['rss1']}}}{tag}") if "{" not in tag else (tag,):
        found = parent.find(candidate)
        if found is not None and (found.text or "").strip():
            return found.text.strip()
    return ""


def parse_feed(xml_bytes: bytes) -> list[FeedItem]:
    root = ET.fromstring(xml_bytes)
    items: list[FeedItem] = []

    rss_items = list(root.iter("item")) + list(root.iter(f"{{{NS['rss1']}}}item"))
    for el in rss_items:
        title = _find_text(el, "title")
        link = _find_text(el, "link")
        if not link:
            link = el.get(f"{{{NS['rdf']}}}about", "")
        if not title or not link:
            continue
        published = _parse_date(
            _find_text(el, "pubDate") or _find_text(el, f"{{{NS['dc']}}}date")
        )
        items.append(
            FeedItem(
                title=strip_html(title),
                link=link,
                published=published,
                summary=strip_html(_find_text(el, "description"))[:1200],
            )
        )
    if items:
        return items

    for el in root.findall("atom:entry", NS):
        title = _text(el.find("atom:title", NS))
        link_el = el.find("atom:link[@rel='alternate']", NS)
        if link_el is None:
            link_el = el.find("atom:link", NS)
        link = link_el.get("href", "") if link_el is not None else ""
        if not title or not link:
            continue
        published = _parse_date(
            _text(el.find("atom:published", NS)) or _text(el.find("atom:updated", NS))
        )
        summary = _text(el.find("atom:summary", NS)) or _text(el.find("atom:content", NS))
        items.append(
            FeedItem(
                title=strip_html(title),
                link=link,
                published=published,
                summary=strip_html(summary)[:1200],
            )
        )
    return items


_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def strip_html(text: str) -> str:
    if not text:
        return ""
    text = _TAG_RE.sub(" ", text)
    for entity, char in (
        ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"),
        ("&quot;", '"'), ("&#39;", "'"), ("&nbsp;", " "), ("&apos;", "'"),
    ):
        text = text.replace(entity, char)
    return _WS_RE.sub(" ", text).strip()


def slugify(text: str, max_len: int = 60) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\s]+', "_", text).strip("_")
    return cleaned[:max_len] if cleaned else "untitled"


def url_hash(url: str) -> str:
    return hashlib.md5(url.encode("utf-8")).hexdigest()[:8]
