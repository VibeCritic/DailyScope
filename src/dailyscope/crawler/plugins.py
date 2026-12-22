"""Auto-discover and load custom source plugins from a directory.

Usage — drop a Python file in ``plugins/`` with a ``crawl()`` function::

    # plugins/my_source.py
    from dailyscope.crawler.rss import Article

    def crawl(limit=10, **kw) -> list[Article]:
        return [Article(title="Hello", link="https://...", source="MySrc",
                        source_code="mysrc")]
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..crawler.rss import Article


def discover_plugins(plugin_dir: str | Path = "plugins") -> list[Path]:
    d = Path(plugin_dir)
    if not d.is_dir():
        return []
    return sorted(p for p in d.glob("*.py") if not p.name.startswith("_"))


def run_plugins(
    plugin_dir: str | Path = "plugins",
    limit: int = 15,
    **kwargs,
) -> list["Article"]:
    files = discover_plugins(plugin_dir)
    if not files:
        return []

    articles: list["Article"] = []
    for path in files:
        name = f"dailyscope_plugin_{path.stem}"
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            continue
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        try:
            spec.loader.exec_module(mod)
            crawl_fn = getattr(mod, "crawl", None)
            if crawl_fn is None:
                print(f"  [plugin:{path.stem}] no crawl() function, skipping")
                continue
            result = crawl_fn(limit=limit, **kwargs)
            articles.extend(result)
            print(f"  [plugin:{path.stem}] {len(result)} articles")
        except Exception as exc:
            print(f"  [plugin:{path.stem}] failed — {exc}")
        finally:
            sys.modules.pop(name, None)

    return articles
