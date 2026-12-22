"""AI-powered news summarization — categorizes, scores, and generates daily digest."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime

from ..config import AIConfig
from .provider import AIProvider, NoAIProvider, create_provider

CATEGORIES_I18N = {
    "zh-TW": ["政治", "科技", "財經", "生活", "國際", "娛樂", "社會", "體育"],
    "en":    ["Politics", "Tech", "Finance", "Life", "International", "Entertainment", "Society", "Sports"],
    "ja":    ["政治", "テクノロジー", "経済", "生活", "国際", "エンタメ", "社会", "スポーツ"],
}

SYSTEM_PROMPTS = {
    "zh-TW": """你是一位專業的新聞編輯。將新聞分類到：政治、科技、財經、生活、國際、娛樂、社會、體育。
每類選 3-5 則最重要的，一句話摘要（30字內），評分 1-10。
產生「今日重點」總覽（3-5 句話）。

回覆 JSON：
{"highlights":"總覽","categories":{"類別":[{"title":"標題","summary":"摘要","score":8,"sources":["來源"]}]}}""",

    "en": """You are a professional news editor. Categorize into: Politics, Tech, Finance, Life, International, Entertainment, Society, Sports.
Pick 3-5 most important per category, one-line summary (<30 words), score 1-10.
Write a "Today's Highlights" overview (3-5 sentences).

Reply JSON:
{"highlights":"overview","categories":{"Category":[{"title":"Title","summary":"Summary","score":8,"sources":["Source"]}]}}""",

    "ja": """あなたはプロの報道編集者です。ニュースを分類：政治、テクノロジー、経済、生活、国際、エンタメ、社会、スポーツ。
各カテゴリから最も重要な3-5件を選び、一行要約（30字以内）、重要度1-10を付与。
「本日のハイライト」概要（3-5文）を生成。

JSON で回答：
{"highlights":"概要","categories":{"カテゴリ":[{"title":"見出し","summary":"要約","score":8,"sources":["出典"]}]}}""",
}

KEYWORD_CATS = {
    "政治": ["總統", "立法", "選舉", "政府", "行政院", "國會", "政黨"],
    "科技": ["AI", "科技", "晶片", "半導體", "台積電", "手機", "軟體", "網路"],
    "財經": ["股市", "經濟", "央行", "利率", "通膨", "GDP", "貿易", "投資"],
    "國際": ["美國", "中國", "日本", "歐洲", "俄羅斯", "戰爭", "外交"],
    "娛樂": ["演唱會", "電影", "明星", "偶像", "綜藝", "音樂"],
    "社會": ["警方", "法院", "犯罪", "事故", "詐騙", "地震", "颱風"],
    "體育": ["棒球", "籃球", "足球", "奧運", "體育", "選手"],
}


@dataclass
class NewsItem:
    title: str
    summary: str
    score: int = 5
    sources: list[str] = field(default_factory=list)
    link: str = ""


@dataclass
class DailySummary:
    date: str
    highlights: str
    categories: dict[str, list[NewsItem]] = field(default_factory=dict)
    trends: list[str] = field(default_factory=list)
    ptt_hot: list[str] = field(default_factory=list)
    model_used: str = "none"
    generated_at: str = ""


def _build_context(articles: list[dict], trends: list[dict], ptt: list[dict]) -> str:
    parts: list[str] = []
    if articles:
        parts.append("## News\n")
        for i, a in enumerate(articles[:80], 1):
            content = (a.get("content") or "")[:200]
            parts.append(f"{i}. [{a.get('source','')}] {a.get('title','')}\n   {content}\n")
    if trends:
        parts.append("\n## Trends\n")
        parts.extend(f"- {t.get('keyword','')} ({t.get('traffic','')})" for t in trends[:15])
    if ptt:
        parts.append("\n## PTT\n")
        parts.extend(f"- [{a.get('board','')}] {a.get('title','')} (+{a.get('push_score',0)})" for a in ptt[:15])
    return "\n".join(parts)


def _keyword_summary(articles: list[dict], lang: str = "zh-TW") -> DailySummary:
    buckets: dict[str, list[dict]] = {}
    for a in articles:
        title = a.get("title", "")
        cat = next((c for c, kws in KEYWORD_CATS.items() if any(k in title for k in kws)), "生活")
        buckets.setdefault(cat, []).append(a)

    categories = {
        cat: [
            NewsItem(title=a["title"], summary=a["title"][:30], score=5, sources=[a.get("source", "")])
            for a in arts[:5]
        ]
        for cat, arts in buckets.items()
    }

    top = [a.get("title", "") for a in articles[:3]]
    highlights = "今日重點：" + "；".join(top) + "。" if top else "今日無重大新聞。"

    return DailySummary(
        date=datetime.now().strftime("%Y-%m-%d"),
        highlights=highlights,
        categories=categories,
        model_used="keyword-fallback",
        generated_at=datetime.now().isoformat(timespec="seconds"),
    )


def _parse_json(text: str) -> dict:
    m = re.search(r"\{[\s\S]*\}", text.strip())
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass
    return {}


def generate_summary(
    articles: list[dict],
    trends: list[dict] | None = None,
    ptt_articles: list[dict] | None = None,
    config: AIConfig | None = None,
    provider: AIProvider | None = None,
) -> DailySummary:
    if config is None:
        config = AIConfig()
    if provider is None:
        provider = create_provider(config)
    lang = config.language

    if isinstance(provider, NoAIProvider):
        return _keyword_summary(articles, lang)

    context = _build_context(articles, trends or [], ptt_articles or [])
    system = SYSTEM_PROMPTS.get(lang, SYSTEM_PROMPTS["zh-TW"])
    today = datetime.now().strftime("%Y-%m-%d")
    prompt = f"Date: {today}\n\n{context}"

    try:
        result = provider.complete(prompt, system=system)
    except Exception as exc:
        print(f"  [ai] LLM failed: {exc}, using keyword fallback")
        return _keyword_summary(articles, lang)

    parsed = _parse_json(result.text)
    if not parsed:
        print("  [ai] Cannot parse response, using keyword fallback")
        return _keyword_summary(articles, lang)

    categories = {
        cat: [
            NewsItem(
                title=it.get("title", ""),
                summary=it.get("summary", ""),
                score=int(it.get("score", 5)),
                sources=it.get("sources", []),
            )
            for it in items
        ]
        for cat, items in parsed.get("categories", {}).items()
        if items
    }

    return DailySummary(
        date=today,
        highlights=parsed.get("highlights", ""),
        categories=categories,
        trends=[t["keyword"] for t in (trends or []) if t.get("keyword")][:10],
        ptt_hot=[f"[{a.get('board','')}] {a.get('title','')}" for a in (ptt_articles or [])[:10]],
        model_used=result.model,
        generated_at=datetime.now().isoformat(timespec="seconds"),
    )
