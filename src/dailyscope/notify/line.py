"""LINE Notify integration — Taiwan's most popular messaging platform."""

from __future__ import annotations

import requests

LINE_NOTIFY_URL = "https://notify-api.line.me/api/notify"


def send_line_notify(token: str, message: str) -> bool:
    if not token:
        return False
    message = message[:1000]
    resp = requests.post(
        LINE_NOTIFY_URL,
        headers={"Authorization": f"Bearer {token}"},
        data={"message": message},
        timeout=15,
    )
    return resp.status_code == 200


def format_line_message(highlights: str, categories: dict, date: str) -> str:
    lines = [f"\n📰 DailyScope {date}", "", highlights, ""]
    for cat, items in list(categories.items())[:4]:
        lines.append(f"\n【{cat}】")
        for item in items[:3]:
            lines.append(f"• {item.title}")
    lines.append("\n🔗 完整報告請見 GitHub Pages")
    return "\n".join(lines)
