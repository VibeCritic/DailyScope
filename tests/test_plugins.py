"""Tests for the plugin discovery and loading system."""

from __future__ import annotations

from pathlib import Path

from dailyscope.crawler.plugins import discover_plugins, run_plugins


def test_discover_no_dir(tmp_path: Path):
    assert discover_plugins(tmp_path / "nonexistent") == []


def test_discover_empty_dir(tmp_path: Path):
    (tmp_path / "plugins").mkdir()
    assert discover_plugins(tmp_path / "plugins") == []


def test_discover_ignores_underscore(tmp_path: Path):
    d = tmp_path / "plugins"
    d.mkdir()
    (d / "_internal.py").write_text("pass")
    (d / "__init__.py").write_text("pass")
    assert discover_plugins(d) == []


def test_discover_ignores_disabled(tmp_path: Path):
    d = tmp_path / "plugins"
    d.mkdir()
    (d / "example.py.disabled").write_text("pass")
    assert discover_plugins(d) == []


def test_discover_finds_plugins(tmp_path: Path):
    d = tmp_path / "plugins"
    d.mkdir()
    (d / "source_a.py").write_text("pass")
    (d / "source_b.py").write_text("pass")
    result = discover_plugins(d)
    assert len(result) == 2


def test_run_plugins_valid(tmp_path: Path):
    d = tmp_path / "plugins"
    d.mkdir()
    (d / "dummy.py").write_text(
        "from dataclasses import dataclass\n"
        "@dataclass\n"
        "class A:\n"
        "    title: str = ''\n"
        "    link: str = ''\n"
        "    source: str = ''\n"
        "    source_code: str = ''\n"
        "    published: object = None\n"
        "    content: str = ''\n"
        "    summary: str = ''\n"
        "\n"
        "def crawl(limit=10, **kw):\n"
        "    return [A(title='Plugin News', source='dummy', source_code='dum')]\n"
    )
    result = run_plugins(d, limit=5)
    assert len(result) == 1
    assert result[0].title == "Plugin News"


def test_run_plugins_no_crawl_fn(tmp_path: Path):
    d = tmp_path / "plugins"
    d.mkdir()
    (d / "broken.py").write_text("x = 1\n")
    result = run_plugins(d)
    assert result == []


def test_run_plugins_exception_handled(tmp_path: Path):
    d = tmp_path / "plugins"
    d.mkdir()
    (d / "bad.py").write_text("def crawl(**kw): raise RuntimeError('boom')\n")
    result = run_plugins(d)
    assert result == []
