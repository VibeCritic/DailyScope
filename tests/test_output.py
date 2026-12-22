"""Tests for output modules — JSON, Markdown, Dashboard, RSS Feed."""

from __future__ import annotations

import json
from pathlib import Path

from dailyscope.ai.summarizer import DailySummary
from dailyscope.output.dashboard import _find_dates, generate_dashboard
from dailyscope.output.json_output import generate_json
from dailyscope.output.markdown import generate_markdown
from dailyscope.output.rss_feed import generate_feed


def test_generate_json(sample_summary: DailySummary, tmp_path: Path):
    path = generate_json(sample_summary, tmp_path)
    assert path.exists()
    data = json.loads(path.read_text())
    assert data["version"] == "1.0"
    assert data["date"] == "2026-12-22"
    assert data["stats"]["total_news"] == 2
    assert data["stats"]["categories"] == 2
    assert "科技" in data["categories"]
    assert (tmp_path / "latest.json").exists()


def test_generate_markdown(sample_summary: DailySummary, tmp_path: Path):
    path = generate_markdown(sample_summary, tmp_path)
    assert path.exists()
    text = path.read_text()
    assert "2026-12-22" in text
    assert "台積電 2 奈米" in text
    assert "★" in text
    assert "Google 熱搜" in text
    assert "PTT 熱門" in text


def test_generate_dashboard(sample_summary: DailySummary, tmp_path: Path):
    tpl_dir = Path(__file__).parent.parent / "templates"
    path = generate_dashboard(sample_summary, tmp_path, tpl_dir)
    assert path.exists()
    html = path.read_text()
    assert "DailyScope" in html
    assert "2026-12-22" in html
    assert "科技" in html
    assert 'id="search"' in html
    date_page = tmp_path / "2026-12-22.html"
    assert date_page.exists()


def test_dashboard_date_navigation(sample_summary: DailySummary, tmp_path: Path):
    tpl_dir = Path(__file__).parent.parent / "templates"
    # Create a fake older page
    (tmp_path / "2026-12-21.html").write_text("<html></html>")
    generate_dashboard(sample_summary, tmp_path, tpl_dir)
    html = (tmp_path / "index.html").read_text()
    assert "2026-12-21.html" in html
    assert "archive.html" in html
    assert (tmp_path / "archive.html").exists()


def test_find_dates(tmp_path: Path):
    (tmp_path / "2026-12-20.html").write_text("")
    (tmp_path / "2026-12-22.html").write_text("")
    (tmp_path / "index.html").write_text("")
    dates = _find_dates(tmp_path)
    assert dates == ["2026-12-20", "2026-12-22"]


def test_generate_feed(sample_summary: DailySummary, tmp_path: Path):
    path = generate_feed(sample_summary, tmp_path)
    assert path.exists()
    xml = path.read_text()
    assert "DailyScope" in xml
    assert "2026-12-22" in xml
    assert "台積電 2 奈米" in xml


def test_feed_valid_xml(sample_summary: DailySummary, tmp_path: Path):
    import xml.etree.ElementTree as ET
    path = generate_feed(sample_summary, tmp_path)
    tree = ET.parse(path)
    root = tree.getroot()
    assert "feed" in root.tag
