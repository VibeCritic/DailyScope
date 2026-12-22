"""Configuration loading from YAML + environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "config.yaml"


@dataclass
class SourceConfig:
    code: str
    name: str
    feed_url: str
    feed_type: str = "rss2"
    category: str = "general"
    enabled: bool = True


@dataclass
class AIConfig:
    provider: str = "none"
    model: str = ""
    api_key: str = ""
    base_url: str = ""
    temperature: float = 0.3
    max_tokens: int = 2000
    language: str = "zh-TW"


@dataclass
class NotifyConfig:
    line_token: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    discord_webhook_url: str = ""
    email_smtp_host: str = ""
    email_smtp_port: int = 587
    email_username: str = ""
    email_password: str = ""
    email_to: str = ""


@dataclass
class OutputConfig:
    markdown: bool = True
    dashboard: bool = True
    json: bool = True
    rss_feed: bool = True
    data_dir: str = "data"
    docs_dir: str = "docs"


@dataclass
class CrawlerConfig:
    rss_limit: int = 15
    ptt_boards: int = 10
    ptt_per_board: int = 5
    trends_limit: int = 20
    request_delay: float = 1.0
    request_timeout: int = 15
    enable_ptt: bool = True
    enable_trends: bool = True


@dataclass
class Config:
    ai: AIConfig = field(default_factory=AIConfig)
    notify: NotifyConfig = field(default_factory=NotifyConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    crawler: CrawlerConfig = field(default_factory=CrawlerConfig)
    sources: list[SourceConfig] = field(default_factory=list)


def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


def load_config(path: str | Path | None = None) -> Config:
    raw: dict[str, Any] = {}
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    if config_path.exists():
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}

    sources_file = config_path.parent / "sources" / "taiwan.yaml"
    source_list: list[SourceConfig] = []
    if sources_file.exists():
        src_raw = yaml.safe_load(sources_file.read_text(encoding="utf-8")) or {}
        for s in src_raw.get("sources", []):
            source_list.append(SourceConfig(**s))

    ai_raw = raw.get("ai", {})
    ai = AIConfig(
        provider=_env("DAILYSCOPE_AI_PROVIDER", ai_raw.get("provider", "none")),
        model=_env("DAILYSCOPE_AI_MODEL", ai_raw.get("model", "")),
        api_key=_env("DAILYSCOPE_AI_API_KEY", ai_raw.get("api_key", "")),
        base_url=_env("DAILYSCOPE_AI_BASE_URL", ai_raw.get("base_url", "")),
        temperature=float(ai_raw.get("temperature", 0.3)),
        max_tokens=int(ai_raw.get("max_tokens", 2000)),
        language=ai_raw.get("language", "zh-TW"),
    )

    notify_raw = raw.get("notify", {})
    notify = NotifyConfig(
        line_token=_env("DAILYSCOPE_LINE_TOKEN", notify_raw.get("line_token", "")),
        telegram_bot_token=_env(
            "DAILYSCOPE_TELEGRAM_BOT_TOKEN",
            notify_raw.get("telegram_bot_token", ""),
        ),
        telegram_chat_id=_env(
            "DAILYSCOPE_TELEGRAM_CHAT_ID",
            notify_raw.get("telegram_chat_id", ""),
        ),
        discord_webhook_url=_env(
            "DAILYSCOPE_DISCORD_WEBHOOK",
            notify_raw.get("discord_webhook_url", ""),
        ),
        email_smtp_host=notify_raw.get("email_smtp_host", ""),
        email_smtp_port=int(notify_raw.get("email_smtp_port", 587)),
        email_username=_env("DAILYSCOPE_EMAIL_USER", notify_raw.get("email_username", "")),
        email_password=_env("DAILYSCOPE_EMAIL_PASS", notify_raw.get("email_password", "")),
        email_to=notify_raw.get("email_to", ""),
    )

    output_raw = raw.get("output", {})
    output = OutputConfig(**{k: v for k, v in output_raw.items() if k in OutputConfig.__dataclass_fields__})

    crawler_raw = raw.get("crawler", {})
    crawler = CrawlerConfig(**{k: v for k, v in crawler_raw.items() if k in CrawlerConfig.__dataclass_fields__})

    return Config(ai=ai, notify=notify, output=output, crawler=crawler, sources=source_list)
