"""Generate an Atom feed of the daily digest — others can subscribe to your DailyScope."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

from ..ai.summarizer import DailySummary

ATOM_NS = "http://www.w3.org/2005/Atom"


def generate_feed(
    summary: DailySummary,
    output_dir: str | Path = "docs",
    site_url: str = "",
) -> Path:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    date_str = summary.date or datetime.now().strftime("%Y-%m-%d")
    updated = summary.generated_at or datetime.now().isoformat(timespec="seconds")
    if not updated.endswith("Z") and "+" not in updated:
        updated += "+08:00"

    feed = Element("feed", xmlns=ATOM_NS)
    SubElement(feed, "title").text = "DailyScope"
    SubElement(feed, "subtitle").text = "AI-powered daily news digest"
    SubElement(feed, "id").text = site_url or "urn:dailyscope:feed"
    SubElement(feed, "updated").text = updated
    SubElement(feed, "link", href=f"{site_url}/feed.xml", rel="self", type="application/atom+xml")
    SubElement(feed, "link", href=site_url or "#", rel="alternate")

    entry = SubElement(feed, "entry")
    SubElement(entry, "title").text = f"DailyScope — {date_str}"
    SubElement(entry, "id").text = f"{site_url}/{date_str}.html" if site_url else f"urn:dailyscope:{date_str}"
    SubElement(entry, "updated").text = updated
    SubElement(entry, "link", href=f"{site_url}/{date_str}.html" if site_url else f"{date_str}.html")

    body_parts = [summary.highlights, ""]
    for cat, items in summary.categories.items():
        body_parts.append(f"[{cat}]")
        for item in items:
            body_parts.append(f"  - {item.title} ({item.score}/10)")
        body_parts.append("")

    SubElement(entry, "summary").text = summary.highlights or ""
    content = SubElement(entry, "content", type="text")
    content.text = "\n".join(body_parts)

    xml_bytes = b'<?xml version="1.0" encoding="utf-8"?>\n' + tostring(feed, encoding="unicode").encode("utf-8")
    filepath = output_path / "feed.xml"
    filepath.write_bytes(xml_bytes)
    return filepath
