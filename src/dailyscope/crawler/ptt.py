"""PTT hot board crawler — scrapes popular articles from Taiwan's largest BBS."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from .base import fetch

BASE_URL = "https://www.ptt.cc"
HOTBOARDS_URL = f"{BASE_URL}/bbs/hotboards.html"
COOKIES = {"over18": "1"}


@dataclass
class Board:
    code: str
    name: str
    category: str
    online: int


@dataclass
class PTTArticle:
    board: str
    title: str
    url: str
    author: str
    posted_at: str
    push_score: int
    content: str
    top_pushes: list[str] = field(default_factory=list)


def _parse_push_score(text: str) -> int:
    text = text.strip()
    if text == "爆":
        return 100
    if text.startswith("X"):
        digits = text[1:]
        return -int(digits) if digits.isdigit() else -10
    if text.isdigit():
        return int(text)
    return 0


def fetch_hot_boards() -> list[Board]:
    resp = fetch(HOTBOARDS_URL, cookies=COOKIES)
    soup = BeautifulSoup(resp.text, "lxml")
    boards = []
    for a in soup.select("a.board"):
        href = a.get("href", "")
        m = re.search(r"/bbs/([^/]+)/index\.html", href)
        if not m:
            continue
        code = m.group(1)
        name_tag = a.select_one(".board-name")
        online_tag = a.select_one(".board-nuser")
        cat_tag = a.select_one(".board-class")
        try:
            online = int(online_tag.get_text(strip=True)) if online_tag else 0
        except ValueError:
            online = 0
        boards.append(Board(
            code=code,
            name=name_tag.get_text(strip=True) if name_tag else code,
            category=cat_tag.get_text(strip=True) if cat_tag else "",
            online=online,
        ))
    return boards


def fetch_board_articles(board: Board) -> list[dict]:
    index_url = f"{BASE_URL}/bbs/{board.code}/index.html"
    resp = fetch(index_url, cookies=COOKIES)
    soup = BeautifulSoup(resp.text, "lxml")
    refs = []
    for entry in soup.select("div.r-ent"):
        title_tag = entry.select_one(".title a")
        if not title_tag:
            continue
        author_tag = entry.select_one(".author")
        date_tag = entry.select_one(".date")
        push_tag = entry.select_one(".nrec")
        refs.append({
            "board": board.code,
            "title": title_tag.get_text(strip=True),
            "url": urljoin(BASE_URL, title_tag.get("href", "")),
            "author": author_tag.get_text(strip=True) if author_tag else "",
            "date": date_tag.get_text(strip=True) if date_tag else "",
            "push_score": _parse_push_score(push_tag.get_text(strip=True) if push_tag else ""),
        })
    return refs


def fetch_article_content(url: str) -> Optional[PTTArticle]:
    try:
        resp = fetch(url, cookies=COOKIES, retries=2)
    except requests.RequestException:
        return None
    soup = BeautifulSoup(resp.text, "lxml")
    main = soup.select_one("#main-content")
    if not main:
        return None

    meta = {}
    for line in main.select(".article-metaline, .article-metaline-right"):
        tag = line.select_one(".article-meta-tag")
        value = line.select_one(".article-meta-value")
        if tag and value:
            meta[tag.get_text(strip=True)] = value.get_text(strip=True)

    pushes = main.select(".push")
    top_pushes = []
    for p in pushes[:5]:
        uid = p.select_one(".push-userid")
        content = p.select_one(".push-content")
        if uid and content:
            top_pushes.append(f"{uid.get_text(strip=True)}{content.get_text(strip=True)}")

    for tag in main.select(".article-metaline, .article-metaline-right, .push, span.f2, span.f3, div.richcontent"):
        tag.extract()
    content = main.get_text("\n", strip=True)

    return PTTArticle(
        board=meta.get("看板", ""),
        title=meta.get("標題", ""),
        url=url,
        author=meta.get("作者", ""),
        posted_at=meta.get("時間", ""),
        push_score=0,
        content=content,
        top_pushes=top_pushes,
    )


def crawl_ptt(
    num_boards: int = 10,
    per_board: int = 5,
    delay: float = 1.0,
) -> list[PTTArticle]:
    print("  [ptt] Fetching hot boards...")
    try:
        boards = fetch_hot_boards()
    except Exception as exc:
        print(f"  [ptt] Failed to fetch hot boards: {exc}")
        return []

    boards = boards[:num_boards]
    today = datetime.now()
    all_articles: list[PTTArticle] = []

    for board in boards:
        print(f"  [ptt/{board.code}] Fetching articles (online: {board.online})...")
        try:
            refs = fetch_board_articles(board)
        except Exception as exc:
            print(f"  [ptt/{board.code}] Failed: {exc}")
            continue
        time.sleep(delay)

        today_refs = [
            r for r in refs
            if _is_today(r["date"], today)
        ]
        today_refs.sort(key=lambda r: r["push_score"], reverse=True)
        today_refs = today_refs[:per_board]

        for ref in today_refs:
            article = fetch_article_content(ref["url"])
            if article:
                article.board = ref["board"]
                article.title = article.title or ref["title"]
                article.push_score = ref["push_score"]
                all_articles.append(article)
            time.sleep(delay)

        print(f"  [ptt/{board.code}] Got {len(today_refs)} articles")

    return all_articles


def _is_today(date_str: str, today: datetime) -> bool:
    parts = date_str.strip().split("/")
    if len(parts) != 2:
        return False
    try:
        month, day = int(parts[0]), int(parts[1])
    except ValueError:
        return False
    return month == today.month and day == today.day
