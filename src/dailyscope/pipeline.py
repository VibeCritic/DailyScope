"""Main pipeline — Fetch → Deduplicate → Summarize → Output → Notify."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
from pathlib import Path

from .ai.summarizer import DailySummary, generate_summary
from .config import Config, load_config
from .crawler.base import FeedCache
from .crawler.ptt import PTTArticle, crawl_ptt
from .crawler.rss import Article, SourceResult, crawl_rss
from .crawler.trends import TrendItem, crawl_trends


def _deduplicate(articles: list[Article], threshold: float = 0.8) -> list[Article]:
    seen: list[str] = []
    unique: list[Article] = []
    for a in articles:
        if not any(SequenceMatcher(None, a.title, t).ratio() > threshold for t in seen):
            seen.append(a.title)
            unique.append(a)
    return unique


def _to_dicts(items: list, keys: list[str]) -> list[dict]:
    return [{k: getattr(a, k, None) for k in keys} for a in items]


def run_pipeline(
    config: Config | None = None,
    config_path: str | None = None,
    dry_run: bool = False,
) -> DailySummary:
    if config is None:
        config = load_config(config_path)

    base_dir = Path(config_path).parent.parent if config_path else Path(".")
    data_dir = base_dir / config.output.data_dir
    docs_dir = base_dir / config.output.docs_dir

    # --- Stage 1: Fetch (concurrent) ---
    t0 = time.monotonic()
    print("\n📥 Stage 1/5: Fetching sources...")

    articles: list[Article] = []
    ptt_articles: list[PTTArticle] = []
    trends: list[TrendItem] = []
    source_results: list[SourceResult] = []

    cache = FeedCache(Path(data_dir / ".feed_cache.json"))
    tasks: dict[str, tuple] = {
        "rss": (crawl_rss, dict(limit=config.crawler.rss_limit,
                                delay=config.crawler.request_delay,
                                fetch_content=not dry_run,
                                cache=cache)),
    }
    if config.crawler.enable_ptt:
        tasks["ptt"] = (crawl_ptt, dict(num_boards=config.crawler.ptt_boards,
                                        per_board=config.crawler.ptt_per_board,
                                        delay=config.crawler.request_delay))
    if config.crawler.enable_trends:
        tasks["trends"] = (crawl_trends, dict(limit=config.crawler.trends_limit,
                                              fetch_related=not dry_run))

    # plugins
    from .crawler.plugins import run_plugins
    plugin_dir = base_dir / "plugins"

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(fn, **kw): tag for tag, (fn, kw) in tasks.items()}
        if plugin_dir.is_dir():
            futures[pool.submit(run_plugins, plugin_dir, config.crawler.rss_limit)] = "plugins"

        def _handle_rss(r: tuple[list[Article], list[SourceResult]]) -> None:
            arts, results = r
            articles.extend(arts)
            source_results.extend(results)

        dest: dict[str, callable] = {
            "rss": _handle_rss,
            "ptt": lambda r: ptt_articles.extend(r),
            "trends": lambda r: trends.extend(r),
            "plugins": lambda r: articles.extend(r),
        }

        for future in as_completed(futures):
            tag = futures[future]
            try:
                result = future.result()
                dest[tag](result)
                count = result[0] if tag == "rss" else result
                print(f"   {tag}: {len(count)} items")
            except Exception as exc:
                print(f"   {tag}: failed — {exc}")

    for sr in source_results:
        if sr.status == "error":
            print(f"   ⚠ {sr.source_name}: fetch error — {sr.error}")
        elif sr.status == "disabled":
            print(f"   ⚠ {sr.source_name}: temporarily disabled — {sr.error}")
        elif sr.status == "no_coverage":
            print(f"   ℹ {sr.source_name}: feed responded but returned no articles")
        elif sr.status == "not_modified":
            print(f"   ℹ {sr.source_name}: not modified (304, skipped re-parse)")

    print(f"   Completed in {time.monotonic() - t0:.1f}s")

    # --- Stage 2: Deduplicate ---
    n_before = len(articles)
    articles = _deduplicate(articles)
    print(f"\n🔄 Stage 2/5: Dedup {n_before} → {len(articles)} articles")

    # --- Stage 3: Summarize ---
    print("\n🤖 Stage 3/5: AI summary...")
    article_keys = ["title", "link", "source", "source_code", "published", "content", "summary"]
    trend_keys = ["keyword", "approx_traffic", "published", "related_terms"]
    ptt_keys = ["board", "title", "url", "author", "push_score"]

    summary = generate_summary(
        articles=_to_dicts(articles, article_keys),
        trends=_to_dicts(trends, trend_keys),
        ptt_articles=_to_dicts(ptt_articles, ptt_keys),
        config=config.ai,
    )

    # --- Stage 4: Output ---
    print("\n📝 Stage 4/5: Outputs...")
    outputs = []

    if config.output.markdown:
        from .output.markdown import generate_markdown
        outputs.append(("Markdown", generate_markdown(summary, data_dir)))

    if config.output.dashboard:
        from .output.dashboard import generate_dashboard
        outputs.append(("Dashboard", generate_dashboard(summary, docs_dir)))

    if config.output.json:
        from .output.json_output import generate_json
        outputs.append(("JSON", generate_json(summary, data_dir)))

    if config.output.rss_feed:
        from .output.rss_feed import generate_feed
        outputs.append(("RSS Feed", generate_feed(summary, docs_dir)))

    for label, path in outputs:
        print(f"   {label}: {path}")

    # --- Stage 5: Notify ---
    print("\n📣 Stage 5/5: Notify...")
    _send_notifications(config, summary)

    print(f"\n✅ Done! {summary.date} · {summary.model_used}")
    return summary


def _send_notifications(config: Config, summary: DailySummary) -> None:
    nc = config.notify
    channels: list[tuple[str, bool, callable]] = []

    if nc.line_token:
        from .notify.line import format_line_message, send_line_notify
        msg = format_line_message(summary.highlights, summary.categories, summary.date)
        channels.append(("LINE", lambda: send_line_notify(nc.line_token, msg)))

    if nc.telegram_bot_token and nc.telegram_chat_id:
        from .notify.telegram import format_telegram_message, send_telegram
        msg = format_telegram_message(summary.highlights, summary.categories, summary.date)
        channels.append(("Telegram", lambda: send_telegram(nc.telegram_bot_token, nc.telegram_chat_id, msg)))

    if nc.discord_webhook_url:
        from .notify.discord import format_discord_message, send_discord
        msg = format_discord_message(summary.highlights, summary.categories, summary.date)
        channels.append(("Discord", lambda: send_discord(nc.discord_webhook_url, msg)))

    if nc.email_smtp_host and nc.email_to:
        from .notify.email_notify import format_email_html, send_email
        subject, body = format_email_html(summary.highlights, summary.categories, summary.date)
        channels.append(("Email", lambda: send_email(
            nc.email_smtp_host, nc.email_smtp_port,
            nc.email_username, nc.email_password, nc.email_to, subject, body)))

    for name, send_fn in channels:
        ok = send_fn()
        print(f"   {name}: {'✓' if ok else '✗'}")
