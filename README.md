<div align="center">

# 📰 DailyScope

**AI-powered daily news digest — Taiwan-first, fork-and-go**

Automatically crawl 13 Taiwan news sources + PTT + Google Trends,
generate AI-summarized daily briefings, and push to LINE / Telegram / Discord.

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-40_passed-brightgreen?logo=pytest&logoColor=white)](#)
[![GitHub Actions](https://img.shields.io/badge/Automation-GitHub_Actions-2088FF?logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![PyPI](https://img.shields.io/badge/PyPI-dailyscope-blue?logo=pypi&logoColor=white)](https://pypi.org/project/dailyscope/)
[![Chrome Extension](https://img.shields.io/badge/Chrome-Extension-4285F4?logo=googlechrome&logoColor=white)](#chrome-extension)
[![Standalone](https://img.shields.io/badge/Standalone-9.4MB_pyz-green)](#standalone-no-install)

[English](#what-is-dailyscope) · [繁體中文](README_zh-TW.md) · [Live Demo](https://vibecritic.github.io/DailyScope/)

<img src="docs/screenshot.jpg" alt="DailyScope Dashboard" width="600">
<br><sub>Light mode · Dark mode auto-adapts to your system preference</sub>

</div>

---

## What is DailyScope?

DailyScope is an open-source news aggregation and AI summarization system. It crawls Taiwan's major news outlets, PTT (Taiwan's Reddit), and Google Trends every day, uses AI to generate a categorized briefing with importance scores, and delivers it to your LINE, Telegram, Discord, or email. Everything runs on GitHub Actions for free — just fork, add your API keys, and you're done.

## 5-Minute Setup

```
1. Fork this repo
2. Go to Settings → Secrets → Actions
3. Add your secrets (see below)
4. Enable GitHub Actions
5. Done! You'll get daily news at 8:00 AM (UTC+8)
```

### Required Secrets

| Secret | Description |
|--------|-------------|
| `DAILYSCOPE_AI_PROVIDER` | `openai` / `anthropic` / `gemini` / `ollama` / `none` |
| `DAILYSCOPE_AI_API_KEY` | Your AI provider API key |

### Optional Secrets (Notifications)

| Secret | Description |
|--------|-------------|
| `DAILYSCOPE_LINE_TOKEN` | [LINE Notify token](https://notify-bot.line.me/my/) |
| `DAILYSCOPE_TELEGRAM_BOT_TOKEN` | Telegram Bot token |
| `DAILYSCOPE_TELEGRAM_CHAT_ID` | Telegram chat ID |
| `DAILYSCOPE_DISCORD_WEBHOOK` | Discord webhook URL |

> **No AI key?** DailyScope still works! It falls back to keyword-based categorization — no AI required.

## Features

| Feature | Description |
|---------|-------------|
| 📡 **13 Taiwan News Sources** | CNA, LTN, PTS, UDN, ETtoday, China Times, TVBS, SETN, Storm, TNL, TechNews + category feeds |
| 💬 **PTT Integration** | Hot boards, trending articles, push score analysis |
| 🔥 **Google Trends** | Daily trending searches with related terms |
| 🤖 **Multi-AI Support** | OpenAI / Claude / Gemini / Ollama (local) — or no AI at all |
| 📱 **LINE Notify** | Push daily briefing to LINE (Taiwan's #1 messenger) |
| 💬 **Telegram / Discord / Email** | 4 notification channels |
| 📊 **HTML Dashboard** | Beautiful static dashboard with light/dark themes on GitHub Pages |
| 🔍 **Search & Filter** | Real-time keyword search + category filter on the dashboard (press `/` to focus) |
| 📅 **History & Archive** | Browse past digests by date, navigate prev/next, month-grouped archive with search |
| 📡 **RSS / Atom Feed** | Subscribe to `docs/feed.xml` from any feed reader |
| 🔌 **Plugin System** | Drop a `.py` file in `plugins/` to add custom sources |
| 🌐 **i18n** | Summaries in 繁體中文, English, or 日本語 — set `language` in config |
| 📝 **Markdown Reports** | Daily digest in Markdown format |
| 📦 **JSON API** | Structured JSON output for integrations |
| ⚡ **Concurrent Fetching** | Parallel crawling with ThreadPoolExecutor |
| 🔄 **Auto Deduplication** | Merge same-story articles from different sources |
| ⚡ **GitHub Actions** | Zero-cost daily automation |
| 🐳 **Docker Support** | One-command self-hosting |
| 🇹🇼 **Taiwan-First** | Traditional Chinese, local sources, LINE integration |

## Supported Sources

| Source | Type | Content |
|--------|------|---------|
| 中央社 CNA | RSS | General / International |
| 自由時報 LTN | RSS | General / Tech |
| 公視新聞 PTS | Atom | General |
| 聯合新聞網 UDN | RSS | General |
| ETtoday | RSS | General |
| 中時電子報 | RSS | General |
| TVBS | RSS | General |
| 三立新聞 SETN | RSS | General |
| 風傳媒 Storm | RSS | Opinion |
| 關鍵評論網 TNL | RSS | Opinion |
| 科技新報 TechNews | RSS | Tech |
| PTT | Web Scraping | Community Discussion |
| Google Trends TW | RSS + API | Search Trends |

## AI Providers

| Provider | Model | Cost |
|----------|-------|------|
| **OpenAI** | GPT-4o-mini (default) | ~$0.01/day |
| **Anthropic** | Claude Haiku 3.5 | ~$0.01/day |
| **Google** | Gemini 2.0 Flash | Free tier available |
| **Ollama** | Llama 3.2 (local) | Free (self-hosted) |
| **None** | Keyword fallback | Free |

## Architecture

```
┌───────────────────────────────────────────────────────┐
│                     DailyScope                        │
├───────────────────────────────────────────────────────┤
│                                                       │
│  ┌────────┐ ┌──────┐ ┌────────────┐ ┌───────────┐   │
│  │RSS (13)│ │ PTT  │ │Google Trend│ │ Plugins/  │   │
│  └───┬────┘ └──┬───┘ └─────┬──────┘ └────┬──────┘   │
│      │         │            │              │          │
│      └─────────┴────────────┴──────────────┘          │
│                      │                                │
│              ┌───────▼───────┐                        │
│              │  Deduplicate  │                        │
│              └───────┬───────┘                        │
│                      │                                │
│              ┌───────▼───────┐                        │
│              │  AI Summarize │  (zh-TW / en / ja)     │
│              │   + Scoring   │                        │
│              └───────┬───────┘                        │
│                      │                                │
│    ┌─────────┬───────┼───────┬──────────┐             │
│    │         │       │       │          │             │
│ ┌──▼───┐ ┌──▼──┐ ┌──▼──┐ ┌──▼───┐ ┌───▼────┐       │
│ │  MD  │ │HTML │ │JSON │ │ Atom │ │ Notify │       │
│ │Report│ │Dash │ │ API │ │ Feed │ │LINE/TG │       │
│ └──────┘ └─────┘ └─────┘ └──────┘ └────────┘       │
│                                                       │
└───────────────────────────────────────────────────────┘
```

## Install

### pip (recommended)

```bash
pip install dailyscope

# With AI provider:
pip install "dailyscope[openai]"    # or [anthropic], [google], [all-ai]
```

### Standalone (no install)

Download a single 9 MB file — just needs Python 3.10+:

```bash
# Download latest .pyz
curl -LO https://github.com/VibeCritic/DailyScope/releases/latest/download/dailyscope.pyz

# Run directly
python dailyscope.pyz run --dry-run
python dailyscope.pyz sources
```

### One-line install script

```bash
curl -fsSL https://raw.githubusercontent.com/VibeCritic/DailyScope/main/scripts/install.sh | bash
```

### Docker

```bash
cp .env.example .env
cp config/config.example.yaml config/config.yaml
docker compose up
```

## Chrome Extension

Browse your daily digest right from the browser toolbar.

1. Download the `browser-extension/` folder
2. Open `chrome://extensions` → Enable Developer mode
3. Click "Load unpacked" → select the folder
4. Click the DailyScope icon to see today's news

The extension fetches from the GitHub Pages JSON API and works offline with cached data.

## Usage

### Run

```bash
# Full pipeline
python -m dailyscope run

# Override AI provider
python -m dailyscope run --provider gemini

# Quick test (skip full-text extraction)
python -m dailyscope run --dry-run

# Test a single source
python -m dailyscope test cna

# List sources
python -m dailyscope sources

# Initialize config from templates
python -m dailyscope config init

# Open latest dashboard
python -m dailyscope preview
```

### Environment Variables

```bash
export DAILYSCOPE_AI_PROVIDER=openai
export DAILYSCOPE_AI_API_KEY=sk-...
export DAILYSCOPE_LINE_TOKEN=your-line-token
```

## Configuration

See [`config/config.example.yaml`](config/config.example.yaml) for all options:

```yaml
ai:
  provider: "openai"          # openai / anthropic / gemini / ollama / none
  model: "gpt-4o-mini"
  temperature: 0.3
  language: "zh-TW"           # zh-TW / en / ja

crawler:
  rss_limit: 15               # Articles per source
  enable_ptt: true
  enable_trends: true

output:
  dashboard: true
  json: true
  rss_feed: true              # Atom feed at docs/feed.xml

notify:
  line_token: ""              # Or use env: DAILYSCOPE_LINE_TOKEN
```

## i18n — Multi-Language Summaries

Set `ai.language` in your config to change the output language:

| Language | Config Value | Summary Language | Category Labels |
|----------|-------------|------------------|-----------------|
| 繁體中文 | `zh-TW` (default) | 繁體中文 | 政治、科技、財經… |
| English | `en` | English | Politics, Tech, Finance… |
| 日本語 | `ja` | 日本語 | 政治、テクノロジー、経済… |

News sources remain the same — only the AI summary output changes language.

## Plugin System

Add custom news sources by dropping a Python file into `plugins/`:

```python
# plugins/my_source.py
from dailyscope.crawler.rss import Article

def crawl(limit: int = 10, **kwargs) -> list[Article]:
    # Your custom crawling logic here
    return [
        Article(title="...", link="https://...",
                source="My Source", source_code="mysrc")
    ]
```

Plugins are auto-discovered and run in parallel alongside built-in sources. See [`plugins/example_source.py.disabled`](plugins/example_source.py.disabled) for a template.

## RSS / Atom Feed

When `output.rss_feed` is enabled (default), each run generates `docs/feed.xml` — an Atom feed that any feed reader can subscribe to. If deployed to GitHub Pages, the feed URL is `https://<user>.github.io/DailyScope/feed.xml`.

The dashboard also shows an RSS icon in the footer when the feed is available.

## Adding Your Own Sources

1. Find the RSS feed URL
2. Write a full-text extractor (optional)
3. Add to `config/sources/taiwan.yaml` or create your own region file

```yaml
# config/sources/japan.yaml
sources:
  - code: nhk
    name: "NHK News"
    feed_url: "https://www.nhk.or.jp/rss/news/cat0.xml"
    feed_type: rss2
    category: general
```

### JSON API

Every run generates `data/latest.json` — structured output for integrations:

```json
{
  "version": "1.0",
  "date": "2026-12-22",
  "highlights": "...",
  "stats": { "total_news": 24, "categories": 7 },
  "categories": { "科技": [{ "title": "...", "score": 9 }] }
}
```

See [`examples/sample_output.json`](examples/sample_output.json) for a full example.

## Project Structure

```
DailyScope/
├── src/dailyscope/
│   ├── crawler/        # RSS, PTT, Google Trends, plugin loader
│   ├── ai/             # Multi-LLM provider + i18n summarizer
│   ├── output/         # Markdown, HTML dashboard, JSON, Atom feed
│   ├── notify/         # LINE, Telegram, Discord, Email
│   ├── pipeline.py     # 5-stage concurrent pipeline
│   └── __main__.py     # CLI (run, test, sources, config, preview)
├── config/             # YAML configuration
├── templates/          # Jinja2 HTML template (light/dark)
├── plugins/            # Custom source plugins (auto-discovered)
├── examples/           # Sample output + demo dashboard + feed
├── .github/workflows/  # GitHub Actions automation
└── docker-compose.yml  # Docker deployment
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). PRs welcome!

## License

[MIT](LICENSE)

---

<div align="center">

**If DailyScope is useful, please give it a ⭐**

Made with ❤️ for Taiwan

</div>
