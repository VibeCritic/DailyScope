"""Generate Markdown daily digest report."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from ..ai.summarizer import DailySummary


def generate_markdown(summary: DailySummary, output_dir: str | Path = "data") -> Path:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    date_str = summary.date or datetime.now().strftime("%Y-%m-%d")
    filepath = output_path / f"{date_str}.md"

    lines = [
        f"# DailyScope 每日新聞摘要 — {date_str}",
        "",
        f"> Generated at {summary.generated_at} by {summary.model_used}",
        "",
        "---",
        "",
        "## 今日重點",
        "",
        summary.highlights or "今日無重大新聞。",
        "",
    ]

    if summary.categories:
        for cat, items in summary.categories.items():
            lines.append(f"## {cat}")
            lines.append("")
            for item in items:
                score_bar = "★" * min(item.score, 10) + "☆" * (10 - min(item.score, 10))
                sources_str = ", ".join(item.sources) if item.sources else ""
                lines.append(f"### {item.title}")
                lines.append("")
                lines.append(f"- **摘要**：{item.summary}")
                lines.append(f"- **重要性**：{score_bar} ({item.score}/10)")
                if sources_str:
                    lines.append(f"- **來源**：{sources_str}")
                lines.append("")

    if summary.trends:
        lines.append("## Google 熱搜趨勢")
        lines.append("")
        for i, keyword in enumerate(summary.trends, 1):
            lines.append(f"{i}. {keyword}")
        lines.append("")

    if summary.ptt_hot:
        lines.append("## PTT 熱門討論")
        lines.append("")
        for topic in summary.ptt_hot:
            lines.append(f"- {topic}")
        lines.append("")

    lines.extend([
        "---",
        "",
        "*Powered by [DailyScope](https://github.com/VibeCritic/DailyScope) — AI-powered daily news digest*",
        "",
    ])

    filepath.write_text("\n".join(lines), encoding="utf-8")
    return filepath
