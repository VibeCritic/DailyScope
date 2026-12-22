"""Tests for configuration loading."""

from __future__ import annotations

from pathlib import Path

from dailyscope.config import Config, CrawlerConfig, OutputConfig, load_config


def test_default_config():
    c = Config()
    assert c.ai.provider == "none"
    assert c.ai.language == "zh-TW"
    assert c.output.dashboard is True
    assert c.output.rss_feed is True
    assert c.crawler.rss_limit == 15
    assert c.crawler.enable_ptt is True


def test_load_config_from_example():
    path = Path(__file__).parent.parent / "config" / "config.example.yaml"
    c = load_config(path)
    assert c.ai.provider == "none"
    assert c.ai.language == "zh-TW"
    assert c.output.rss_feed is True


def test_load_config_missing_file(tmp_path):
    c = load_config(tmp_path / "nonexistent.yaml")
    assert c.ai.provider == "none"
    assert c.sources == []


def test_output_config_defaults():
    o = OutputConfig()
    assert o.markdown is True
    assert o.json is True
    assert o.rss_feed is True
    assert o.data_dir == "data"
    assert o.docs_dir == "docs"


def test_crawler_config_defaults():
    c = CrawlerConfig()
    assert c.rss_limit == 15
    assert c.ptt_boards == 10
    assert c.ptt_per_board == 5
    assert c.request_delay == 1.0
