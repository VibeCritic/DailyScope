"""Shared fixtures for DailyScope tests."""

from __future__ import annotations

import pytest

from dailyscope.ai.summarizer import DailySummary, NewsItem
from dailyscope.config import Config
from dailyscope.crawler.rss import Article


@pytest.fixture
def sample_articles() -> list[Article]:
    return [
        Article(
            title="台積電 2 奈米製程量產時程提前",
            link="https://example.com/1",
            source="中央社",
            source_code="cna",
            published=None,
            content="台積電宣布 2 奈米量產提前至明年 Q2",
        ),
        Article(
            title="行政院通過數位信任法草案",
            link="https://example.com/2",
            source="自由時報",
            source_code="ltn",
            published=None,
            content="草案建立 AI 治理框架",
        ),
        Article(
            title="中央氣象署發布東北季風特報",
            link="https://example.com/3",
            source="公視",
            source_code="pts",
            published=None,
            content="北部降溫至 14 度",
        ),
    ]


@pytest.fixture
def sample_summary() -> DailySummary:
    return DailySummary(
        date="2026-12-22",
        highlights="台積電宣布量產提前。行政院通過數位信任法。",
        categories={
            "科技": [
                NewsItem(title="台積電 2 奈米", summary="量產提前", score=9, sources=["中央社"]),
            ],
            "政治": [
                NewsItem(title="數位信任法", summary="AI 治理", score=8, sources=["自由時報"]),
            ],
        },
        trends=["台積電", "數位信任法"],
        ptt_hot=["[Gossiping] 台積電又拉了"],
        model_used="test",
        generated_at="2026-12-22T08:00:00",
    )


@pytest.fixture
def default_config() -> Config:
    return Config()
