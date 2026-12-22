"""Email notification via SMTP."""

from __future__ import annotations

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def send_email(
    smtp_host: str,
    smtp_port: int,
    username: str,
    password: str,
    to_addr: str,
    subject: str,
    body_html: str,
) -> bool:
    if not all([smtp_host, username, password, to_addr]):
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = username
    msg["To"] = to_addr
    msg.attach(MIMEText(body_html, "html", "utf-8"))

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            server.starttls()
            server.login(username, password)
            server.sendmail(username, [to_addr], msg.as_string())
        return True
    except Exception:
        return False


def format_email_html(highlights: str, categories: dict, date: str) -> tuple[str, str]:
    subject = f"📰 DailyScope 每日新聞摘要 — {date}"

    cat_html = ""
    for cat, items in categories.items():
        item_list = "".join(
            f"<li><strong>{item.title}</strong>：{item.summary}</li>" for item in items[:5]
        )
        cat_html += f"<h3>{cat}</h3><ul>{item_list}</ul>"

    body = f"""
    <div style="max-width:600px;margin:0 auto;font-family:sans-serif;">
        <h1 style="color:#1a1a2e;">📰 DailyScope {date}</h1>
        <div style="background:#f0f0f5;padding:16px;border-radius:8px;margin:16px 0;">
            <p>{highlights}</p>
        </div>
        {cat_html}
        <hr>
        <p style="color:#666;font-size:12px;">
            Powered by <a href="https://github.com/VibeCritic/DailyScope">DailyScope</a>
        </p>
    </div>
    """
    return subject, body
