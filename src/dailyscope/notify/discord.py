"""Discord Webhook notification channel."""

from __future__ import annotations

import requests


def send_discord(webhook_url: str, message: str) -> bool:
    if not webhook_url:
        return False
    resp = requests.post(
        webhook_url,
        json={"content": message[:2000]},
        timeout=15,
    )
    return resp.status_code in (200, 204)


def format_discord_message(highlights: str, categories: dict, date: str) -> str:
    lines = [f"**📰 DailyScope {date}**", "", highlights, ""]
    for cat, items in list(categories.items())[:5]:
        lines.append(f"\n**{cat}**")
        for item in items[:3]:
            lines.append(f"• {item.title}")
    return "\n".join(lines)
