"""Tests for the AI summarizer and keyword fallback."""

from __future__ import annotations

from dailyscope.ai.summarizer import (
    CATEGORIES_I18N,
    SYSTEM_PROMPTS,
    DailySummary,
    NewsItem,
    _build_context,
    _keyword_summary,
    _parse_json,
)


def test_i18n_languages():
    assert set(SYSTEM_PROMPTS.keys()) == {"zh-TW", "en", "ja"}
    assert set(CATEGORIES_I18N.keys()) == {"zh-TW", "en", "ja"}
    for lang, cats in CATEGORIES_I18N.items():
        assert len(cats) == 8, f"{lang} should have 8 categories"


def test_news_item_defaults():
    item = NewsItem(title="Test", summary="Summary")
    assert item.score == 5
    assert item.sources == []
    assert item.link == ""


def test_news_item_with_link():
    item = NewsItem(title="Test", summary="S", link="https://example.com")
    assert item.link == "https://example.com"


def test_daily_summary_defaults():
    s = DailySummary(date="2026-01-01", highlights="None")
    assert s.trends == []
    assert s.ptt_hot == []
    assert s.model_used == "none"


def test_build_context_with_articles():
    articles = [{"title": "Test News", "source": "CNA", "content": "Some content"}]
    ctx = _build_context(articles, [], [])
    assert "Test News" in ctx
    assert "CNA" in ctx


def test_build_context_with_trends():
    trends = [{"keyword": "台積電", "traffic": "50K"}]
    ctx = _build_context([], trends, [])
    assert "台積電" in ctx


def test_build_context_with_ptt():
    ptt = [{"board": "Gossiping", "title": "Hot topic", "push_score": 100}]
    ctx = _build_context([], [], ptt)
    assert "Gossiping" in ctx
    assert "Hot topic" in ctx


def test_keyword_summary_categorizes():
    articles = [
        {"title": "台積電最新晶片技術突破", "source": "科技新報"},
        {"title": "總統宣布新政策方向", "source": "中央社"},
        {"title": "股市大漲創新高", "source": "經濟日報"},
        {"title": "地震警報發布", "source": "公視"},
    ]
    summary = _keyword_summary(articles)
    assert isinstance(summary, DailySummary)
    assert summary.model_used == "keyword-fallback"
    cats = summary.categories
    assert any("科技" in c for c in cats)
    assert any("政治" in c for c in cats)
    assert any("財經" in c for c in cats)
    assert any("社會" in c for c in cats)


def test_keyword_summary_fallback_to_life():
    articles = [{"title": "天氣很好適合出去玩", "source": "生活"}]
    summary = _keyword_summary(articles)
    assert "生活" in summary.categories


def test_keyword_summary_highlights():
    articles = [{"title": "Important news A", "source": "X"}]
    summary = _keyword_summary(articles)
    assert "今日重點" in summary.highlights


def test_keyword_summary_empty():
    summary = _keyword_summary([])
    assert "今日無重大新聞" in summary.highlights


def test_parse_json_valid():
    result = _parse_json('{"highlights": "test", "categories": {}}')
    assert result["highlights"] == "test"


def test_parse_json_with_wrapper():
    result = _parse_json('Here is the JSON:\n{"key": "value"}\nDone.')
    assert result["key"] == "value"


def test_parse_json_invalid():
    result = _parse_json("not json at all")
    assert result == {}
