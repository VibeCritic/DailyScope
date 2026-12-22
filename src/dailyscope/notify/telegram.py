"""Telegram Bot notification channel."""

from __future__ import annotations

import requests

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


def send_telegram(bot_token: str, chat_id: str, message: str) -> bool:
    if not bot_token or not chat_id:
        return False
    resp = requests.post(
        TELEGRAM_API.format(token=bot_token),
        json={"chat_id": chat_id, "text": message[:4096], "parse_mode": "Markdown"},
        timeout=15,
    )
    return resp.status_code == 200


def format_telegram_message(highlights: str, categories: dict, date: str) -> str:
    lines = [f"*📰 DailyScope {date}*", "", highlights, ""]
    for cat, items in list(categories.items())[:5]:
        lines.append(f"\n*{cat}*")
        for item in items[:3]:
            lines.append(f"• {item.title}")
    return "\n".join(lines)
