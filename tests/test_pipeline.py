"""Tests for the pipeline deduplication and data conversion."""

from __future__ import annotations

from dailyscope.crawler.rss import Article
from dailyscope.pipeline import _deduplicate, _to_dicts


def test_deduplicate_removes_similar(sample_articles):
    duped = sample_articles + [
        Article(
            title="台積電 2 奈米製程量產時程提前了",
            link="https://example.com/dup",
            source="ETtoday",
            source_code="ettoday",
            published=None,
            content="Same story",
        ),
    ]
    result = _deduplicate(duped)
    assert len(result) == len(sample_articles)


def test_deduplicate_keeps_unique(sample_articles):
    result = _deduplicate(sample_articles)
    assert len(result) == len(sample_articles)


def test_deduplicate_empty():
    assert _deduplicate([]) == []


def test_deduplicate_threshold():
    arts = [
        Article(title="ABC DEF", link="", source="", source_code="", published=None, content=""),
        Article(title="ABC DEG", link="", source="", source_code="", published=None, content=""),
    ]
    result_strict = _deduplicate(arts, threshold=0.95)
    assert len(result_strict) == 2
    result_loose = _deduplicate(arts, threshold=0.5)
    assert len(result_loose) == 1


def test_to_dicts(sample_articles):
    keys = ["title", "source", "link"]
    result = _to_dicts(sample_articles, keys)
    assert len(result) == len(sample_articles)
    for d in result:
        assert set(d.keys()) == set(keys)
        assert isinstance(d["title"], str)


def test_to_dicts_missing_key(sample_articles):
    result = _to_dicts(sample_articles, ["title", "nonexistent"])
    assert result[0]["nonexistent"] is None
