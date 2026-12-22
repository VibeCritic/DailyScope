"""CLI entry point — python -m dailyscope."""

from __future__ import annotations

import argparse
import shutil
import sys
import webbrowser
from pathlib import Path

from . import __version__


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="dailyscope",
        description="DailyScope — AI-powered daily news digest for Taiwan",
    )
    parser.add_argument("--version", action="version", version=f"dailyscope {__version__}")

    sub = parser.add_subparsers(dest="command")

    # --- run ---
    run_p = sub.add_parser("run", help="Run the full pipeline")
    run_p.add_argument("--config", default=None, help="Path to config.yaml")
    run_p.add_argument("--dry-run", action="store_true", help="Skip full-text extraction")
    run_p.add_argument(
        "--provider", default=None,
        help="Override AI provider (openai/anthropic/gemini/ollama/none)",
    )

    # --- test ---
    test_p = sub.add_parser("test", help="Quick test: crawl a single source")
    test_p.add_argument(
        "source", nargs="?", default=None,
        help="Source code to test (e.g. cna, ltn)",
    )
    test_p.add_argument("--list", action="store_true", help="List available source codes")

    # --- sources ---
    sub.add_parser("sources", help="List available news sources")

    # --- preview ---
    sub.add_parser("preview", help="Open the latest dashboard in a browser")

    # --- config ---
    config_p = sub.add_parser("config", help="Config utilities")
    config_sub = config_p.add_subparsers(dest="config_command")
    config_sub.add_parser("init", help="Generate config files from templates")

    args = parser.parse_args()

    if args.command == "run":
        _cmd_run(args)
    elif args.command == "test":
        _cmd_test(args)
    elif args.command == "sources":
        _cmd_sources()
    elif args.command == "preview":
        _cmd_preview()
    elif args.command == "config":
        if args.config_command == "init":
            _cmd_config_init()
        else:
            config_p.print_help()
    else:
        parser.print_help()
        sys.exit(1)


def _cmd_run(args: argparse.Namespace) -> None:
    from .config import load_config
    from .pipeline import run_pipeline

    config = load_config(args.config)
    if args.provider:
        config.ai.provider = args.provider
    run_pipeline(config=config, config_path=args.config, dry_run=args.dry_run)


def _cmd_test(args: argparse.Namespace) -> None:
    from .crawler.rss import TAIWAN_SOURCES, crawl_rss

    if args.list or args.source is None:
        print("Available source codes:")
        for s in TAIWAN_SOURCES:
            print(f"  {s.code:<14} {s.name}")
        if args.source is None and not args.list:
            print("\nUsage: dailyscope test <source_code>")
        return

    matched = [s for s in TAIWAN_SOURCES if s.code == args.source]
    if not matched:
        print(f"Unknown source: {args.source}")
        print("Run 'dailyscope test --list' to see available codes.")
        sys.exit(1)

    src = matched[0]
    print(f"Testing source: {src.name} ({src.code})")
    print(f"Feed URL: {src.feed_url}\n")

    articles = crawl_rss(sources=[args.source], limit=5, fetch_content=True)
    if not articles:
        print("No articles fetched.")
        return

    for i, a in enumerate(articles, 1):
        content_preview = (a.content or "")[:100].replace("\n", " ")
        print(f"{i}. {a.title}")
        print(f"   Source: {a.source}")
        print(f"   Link: {a.link}")
        if content_preview:
            print(f"   Content: {content_preview}...")
        print()

    print(f"Fetched {len(articles)} articles from {src.name}.")


def _cmd_sources() -> None:
    from .crawler.rss import TAIWAN_SOURCES

    print(f"\n{'Code':<14} {'Name':<20} {'Type':<8} {'Feed URL'}")
    print("─" * 72)
    for s in TAIWAN_SOURCES:
        print(f"{s.code:<14} {s.name:<20} {s.feed_type:<8} {s.feed_url}")
    print(f"\nTotal: {len(TAIWAN_SOURCES)} sources\n")


def _cmd_preview() -> None:
    candidates = [Path("docs/index.html"), Path("output/index.html")]
    for p in candidates:
        if p.exists():
            print(f"Opening {p} in browser...")
            webbrowser.open(p.resolve().as_uri())
            return
    print("No dashboard found. Run 'dailyscope run' first.")


def _cmd_config_init() -> None:
    root = Path(__file__).resolve().parents[2]
    config_dir = Path("config")
    config_dir.mkdir(exist_ok=True)
    (config_dir / "sources").mkdir(exist_ok=True)

    example = root / "config" / "config.example.yaml"
    target = config_dir / "config.yaml"

    if target.exists():
        print(f"Config already exists at {target}")
    elif example.exists():
        shutil.copy(example, target)
        print(f"Created {target} from template")
    else:
        print("Template not found. Copy config.example.yaml manually.")

    sources_src = root / "config" / "sources" / "taiwan.yaml"
    sources_dst = config_dir / "sources" / "taiwan.yaml"
    if not sources_dst.exists() and sources_src.exists():
        shutil.copy(sources_src, sources_dst)
        print(f"Created {sources_dst}")

    env_src = root / ".env.example"
    env_dst = Path(".env")
    if not env_dst.exists() and env_src.exists():
        shutil.copy(env_src, env_dst)
        print(f"Created {env_dst}")

    print("\nDone! Edit config/config.yaml and .env with your settings.")


if __name__ == "__main__":
    main()
