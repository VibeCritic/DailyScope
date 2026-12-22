"""Generate structured JSON output for API consumers and integrations."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from ..ai.summarizer import DailySummary


def generate_json(summary: DailySummary, output_dir: str | Path = "data") -> Path:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    date_str = summary.date or datetime.now().strftime("%Y-%m-%d")
    filepath = output_path / f"{date_str}.json"

    data = {
        "version": "1.0",
        "date": date_str,
        "highlights": summary.highlights,
        "model_used": summary.model_used,
        "generated_at": summary.generated_at,
        "stats": {
            "total_news": sum(len(v) for v in summary.categories.values()),
            "categories": len(summary.categories),
            "trends": len(summary.trends),
            "ptt_hot": len(summary.ptt_hot),
        },
        "categories": {
            cat: [
                {
                    "title": item.title,
                    "summary": item.summary,
                    "score": item.score,
                    "sources": item.sources,
                }
                for item in items
            ]
            for cat, items in summary.categories.items()
        },
        "trends": summary.trends,
        "ptt_hot": summary.ptt_hot,
    }

    filepath.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    latest = output_path / "latest.json"
    latest.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    return filepath
