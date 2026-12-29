"""Shared HTTP utilities and feed parsing for all crawlers."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

logger = logging.getLogger("dailyscope")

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
    published: datetime | None = None
    published_raw: str = ""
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
    allow_304: bool = False,
) -> requests.Response:
    headers = dict(HEADERS)
    if extra_headers:
        headers.update(extra_headers)

    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            resp = requests.get(url, headers=headers, timeout=timeout, cookies=cookies)
            if allow_304 and resp.status_code == 304:
                return resp
            if resp.status_code in (429, 503) and attempt < retries - 1:
                time.sleep(_retry_delay(resp, backoff, attempt))
                continue
            resp.raise_for_status()
            content_type = resp.headers.get("content-type", "")
            if "xml" not in content_type and "rss" not in content_type and "atom" not in content_type:
                if "text/html" in content_type and resp.url != url:
                    logger.warning("[fetch] %s returned text/html (possible challenge page)", url)
            return resp
        except requests.RequestException as exc:
            last_exc = exc
            r = getattr(exc, "response", None)
            if r is not None and r.status_code in (403, 404):
                raise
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
        if 0 < wait <= 600:
            return wait + 2
    return backoff * (2**attempt)


def _parse_date(raw: str) -> datetime | None:
    raw = (raw or "").strip()
    if not raw:
        return None
    dt = None
    try:
        dt = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        pass
    if dt is None:
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt is not None and dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc)
    return dt


def _text(el: ET.Element | None) -> str:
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
        raw_date = _find_text(el, "pubDate") or _find_text(el, f"{{{NS['dc']}}}date")
        items.append(
            FeedItem(
                title=strip_html(title),
                link=link,
                published=_parse_date(raw_date),
                published_raw=raw_date,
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
        raw_date = _text(el.find("atom:published", NS)) or _text(el.find("atom:updated", NS))
        summary = _text(el.find("atom:summary", NS)) or _text(el.find("atom:content", NS))
        items.append(
            FeedItem(
                title=strip_html(title),
                link=link,
                published=_parse_date(raw_date),
                published_raw=raw_date,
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


class FeedCache:
    """Per-source conditional-request headers and health tracking.

    Stores etag/last-modified for conditional requests, plus per-source
    failure counts and disabled_until so persistently broken feeds stop
    wasting requests.
    """

    _MAX_DISABLE = 21600  # 6 hours

    def __init__(self, cache_path: Path | None = None):
        self._path = cache_path or Path("data/.feed_cache.json")
        self._data: dict[str, dict] = {}
        if self._path.exists():
            try:
                self._data = json.loads(self._path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self._data = {}

    def _entry(self, url: str) -> dict:
        return self._data.setdefault(url, {})

    def headers_for(self, url: str) -> dict[str, str]:
        entry = self._data.get(url, {})
        h: dict[str, str] = {}
        if entry.get("etag"):
            h["If-None-Match"] = entry["etag"]
        if entry.get("last_modified"):
            h["If-Modified-Since"] = entry["last_modified"]
        return h

    def is_disabled(self, url: str) -> bool:
        until = self._data.get(url, {}).get("disabled_until")
        if not until:
            return False
        return datetime.fromisoformat(until) > datetime.now(timezone.utc)

    def disabled_reason(self, url: str) -> str:
        return self._data.get(url, {}).get("last_error", "")

    def record_ok(self, url: str, resp: requests.Response) -> None:
        entry = self._entry(url)
        if resp.headers.get("ETag"):
            entry["etag"] = resp.headers["ETag"]
        if resp.headers.get("Last-Modified"):
            entry["last_modified"] = resp.headers["Last-Modified"]
        entry["last_status"] = resp.status_code
        entry["last_checked_at"] = datetime.now(timezone.utc).isoformat()
        if resp.status_code != 304:
            entry["last_ok_at"] = datetime.now(timezone.utc).isoformat()
        entry["consecutive_failures"] = 0
        entry.pop("disabled_until", None)
        entry.pop("last_error", None)

    def record_failure(self, url: str, status: int | None, error: str) -> None:
        entry = self._entry(url)
        n = entry.get("consecutive_failures", 0) + 1
        entry["consecutive_failures"] = n
        entry["last_status"] = status
        entry["last_error"] = error
        entry["last_checked_at"] = datetime.now(timezone.utc).isoformat()

        if status in (403, 404):
            disable_secs = 86400
        elif n >= 3:
            disable_secs = min(3600 * (2 ** (n - 3)), self._MAX_DISABLE)
        else:
            disable_secs = 0

        if disable_secs:
            entry["disabled_until"] = (
                datetime.now(timezone.utc) + timedelta(seconds=disable_secs)
            ).isoformat()

    def update(self, url: str, resp: requests.Response) -> None:
        self.record_ok(url, resp)

    def save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(self._data, indent=2), encoding="utf-8")
