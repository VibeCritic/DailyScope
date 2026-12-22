<div align="center">

# 📰 DailyScope

**AI 驅動的每日新聞摘要 — 台灣優先，Fork 即用**

自動爬取 13 個台灣新聞來源 + PTT + Google 熱搜，
用 AI 產生每日新聞簡報，推送到 LINE / Telegram / Discord。

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/測試-40_通過-brightgreen?logo=pytest&logoColor=white)](#)
[![GitHub Actions](https://img.shields.io/badge/自動化-GitHub_Actions-2088FF?logo=github-actions&logoColor=white)](https://github.com/features/actions)

[English](README.md) · [繁體中文](#dailyscope-是什麼)

<img src="docs/screenshot.jpg" alt="DailyScope 看板" width="600">
<br><sub>亮色模式 · 深色模式會自動跟隨系統設定</sub>

</div>

---

## DailyScope 是什麼？

DailyScope 是開源的新聞聚合與 AI 摘要系統。每天自動爬取台灣主流媒體、PTT 熱門文章和 Google 熱搜趨勢，透過 AI 生成分類新聞簡報（附重要度評分），推送到你的 LINE、Telegram、Discord 或 Email。全程在 GitHub Actions 免費運行——只要 Fork、設定 API Key，就完成了。

## 5 分鐘快速設定

```
1. Fork 這個 repo
2. 到 Settings → Secrets → Actions
3. 新增你的 secrets（見下表）
4. 啟用 GitHub Actions
5. 完成！每天早上 8 點會收到新聞摘要
```

### 必要 Secrets

| Secret | 說明 |
|--------|------|
| `DAILYSCOPE_AI_PROVIDER` | `openai` / `anthropic` / `gemini` / `ollama` / `none` |
| `DAILYSCOPE_AI_API_KEY` | 你的 AI API Key |

### 可選 Secrets（推送通知）

| Secret | 說明 |
|--------|------|
| `DAILYSCOPE_LINE_TOKEN` | [LINE Notify 權杖](https://notify-bot.line.me/my/) |
| `DAILYSCOPE_TELEGRAM_BOT_TOKEN` | Telegram Bot 權杖 |
| `DAILYSCOPE_TELEGRAM_CHAT_ID` | Telegram 聊天 ID |
| `DAILYSCOPE_DISCORD_WEBHOOK` | Discord Webhook URL |

> **沒有 AI Key？** 沒問題！DailyScope 會自動回退到關鍵詞分類——完全不需要 AI。

## 功能特色

| 功能 | 說明 |
|------|------|
| 📡 **13 個台灣新聞源** | 中央社、自由時報、公視、聯合、ETtoday、中時、TVBS、三立、風傳媒、關鍵評論網、科技新報 |
| 💬 **PTT 整合** | 熱門看板、熱門文章、推文分數分析 |
| 🔥 **Google 熱搜** | 每日熱搜趨勢與相關詞 |
| 🤖 **多 AI 支援** | OpenAI / Claude / Gemini / Ollama（本地）— 或不用 AI |
| 📱 **LINE 推送** | 每日簡報直接推到 LINE（台灣人必備） |
| 💬 **Telegram / Discord / Email** | 四種推送管道 |
| 📊 **HTML 看板** | 精美靜態看板，亮色/深色雙主題，部署到 GitHub Pages |
| 🔍 **搜尋與篩選** | 即時關鍵字搜尋 + 分類篩選，按 `/` 快速聚焦搜尋欄 |
| 📅 **歷史瀏覽與封存** | 按日期瀏覽過去的摘要，前/後日導覽，按月分組的封存頁面含搜尋 |
| 📡 **RSS / Atom 訂閱** | 任何 RSS 閱讀器都能訂閱 `docs/feed.xml` |
| 🔌 **外掛系統** | 把 `.py` 檔案放到 `plugins/` 即可新增自訂來源 |
| 🌐 **多語言** | 摘要支援繁體中文、English、日本語——在設定檔切換 |
| 📝 **Markdown 報告** | 每日摘要 Markdown 格式 |
| 📦 **JSON API** | 結構化 JSON 輸出，方便串接 |
| ⚡ **並行爬取** | ThreadPoolExecutor 多源同時抓取 |
| 🔄 **自動去重** | 不同來源的同一則新聞自動合併 |
| ⚡ **GitHub Actions** | 零成本每日自動化 |
| 🐳 **Docker 支援** | 一行指令自架 |

## 支援的新聞來源

| 來源 | 類型 | 分類 |
|------|------|------|
| 中央社 CNA | RSS | 綜合 / 國際 |
| 自由時報 LTN | RSS | 綜合 / 科技 |
| 公視新聞 PTS | Atom | 綜合 |
| 聯合新聞網 UDN | RSS | 綜合 |
| ETtoday | RSS | 綜合 |
| 中時電子報 | RSS | 綜合 |
| TVBS | RSS | 綜合 |
| 三立新聞 SETN | RSS | 綜合 |
| 風傳媒 Storm | RSS | 評論 |
| 關鍵評論網 TNL | RSS | 評論 |
| 科技新報 TechNews | RSS | 科技 |
| PTT | 網頁爬蟲 | 社群討論 |
| Google 熱搜 TW | RSS + API | 搜尋趨勢 |

## AI 供應商

| 供應商 | 預設模型 | 費用 |
|--------|---------|------|
| **OpenAI** | GPT-4o-mini | 約 $0.01/天 |
| **Anthropic** | Claude Haiku 3.5 | 約 $0.01/天 |
| **Google** | Gemini 2.0 Flash | 有免費額度 |
| **Ollama** | Llama 3.2（本地） | 免費（自架） |
| **None** | 關鍵詞回退 | 免費 |

## 本地使用

```bash
# 安裝
pip install -e .

# 執行完整 pipeline
python -m dailyscope run

# 指定 AI 供應商
python -m dailyscope run --provider gemini

# 快速測試（跳過全文擷取）
python -m dailyscope run --dry-run

# 測試單一來源
python -m dailyscope test cna

# 列出新聞源
python -m dailyscope sources

# 初始化設定檔
python -m dailyscope config init

# 開啟看板
python -m dailyscope preview
```

## Docker 部署

```bash
cp .env.example .env
cp config/config.example.yaml config/config.yaml
# 編輯 .env 和 config.yaml

docker compose up
```

## 設定

參見 [`config/config.example.yaml`](config/config.example.yaml)：

```yaml
ai:
  provider: "openai"          # openai / anthropic / gemini / ollama / none
  model: "gpt-4o-mini"
  temperature: 0.3
  language: "zh-TW"           # zh-TW / en / ja

crawler:
  rss_limit: 15               # 每個來源的文章數
  enable_ptt: true
  enable_trends: true

output:
  dashboard: true
  json: true
  rss_feed: true              # Atom feed（docs/feed.xml）

notify:
  line_token: ""              # 或用環境變數 DAILYSCOPE_LINE_TOKEN
```

## 多語言摘要

在設定檔中修改 `ai.language` 即可切換輸出語言：

| 語言 | 設定值 | 摘要語言 | 分類標籤 |
|------|-------|---------|---------|
| 繁體中文 | `zh-TW`（預設） | 繁體中文 | 政治、科技、財經… |
| English | `en` | English | Politics, Tech, Finance… |
| 日本語 | `ja` | 日本語 | 政治、テクノロジー、経済… |

新聞來源不變——只有 AI 摘要的輸出語言改變。

## 外掛系統

把 Python 檔案放到 `plugins/` 目錄即可新增自訂新聞來源：

```python
# plugins/my_source.py
from dailyscope.crawler.rss import Article

def crawl(limit: int = 10, **kwargs) -> list[Article]:
    # 你的自訂爬蟲邏輯
    return [
        Article(title="...", link="https://...",
                source="我的來源", source_code="mysrc")
    ]
```

外掛會自動被發現，與內建來源並行執行。範本請見 [`plugins/example_source.py.disabled`](plugins/example_source.py.disabled)。

## RSS / Atom 訂閱

當 `output.rss_feed` 啟用時（預設開啟），每次執行會產生 `docs/feed.xml`——任何 RSS 閱讀器都能訂閱。部署到 GitHub Pages 後，訂閱網址為 `https://<user>.github.io/DailyScope/feed.xml`。

看板頁尾也會顯示 RSS 訂閱連結。

## 新增你自己的新聞源

在 `config/sources/` 下新增 YAML 檔案：

```yaml
# config/sources/japan.yaml
sources:
  - code: nhk
    name: "NHK 新聞"
    feed_url: "https://www.nhk.or.jp/rss/news/cat0.xml"
    feed_type: rss2
    category: general
```

## 貢獻

歡迎貢獻！詳見 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 授權

[MIT](LICENSE)

---

<div align="center">

**覺得 DailyScope 有用的話，請給個 ⭐**

Made with ❤️ for Taiwan 🇹🇼

</div>
