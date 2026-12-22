"""Generate static HTML dashboard with date navigation and archive."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from ..ai.summarizer import DailySummary

TEMPLATE_DIR = Path(__file__).resolve().parents[3] / "templates"


def _find_dates(output_dir: Path) -> list[str]:
    """Scan for existing date pages and return sorted date strings."""
    return sorted(
        p.stem for p in output_dir.glob("????-??-??.html")
        if p.stem[0].isdigit()
    )


def generate_dashboard(
    summary: DailySummary,
    output_dir: str | Path = "docs",
    template_dir: str | Path | None = None,
) -> Path:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    tpl_dir = Path(template_dir) if template_dir else TEMPLATE_DIR
    env = Environment(loader=FileSystemLoader(str(tpl_dir)), autoescape=True)
    template = env.get_template("dashboard.html")

    date_str = summary.date or datetime.now().strftime("%Y-%m-%d")
    existing = _find_dates(out)
    all_dates = sorted(set(existing + [date_str]))
    idx = all_dates.index(date_str)

    ctx = dict(
        date=date_str,
        highlights=summary.highlights,
        categories=summary.categories,
        trends=summary.trends,
        ptt_hot=summary.ptt_hot,
        model_used=summary.model_used,
        generated_at=summary.generated_at,
        year=datetime.now().year,
        prev_date=all_dates[idx - 1] if idx > 0 else None,
        next_date=all_dates[idx + 1] if idx < len(all_dates) - 1 else None,
        archive_dates=all_dates if len(all_dates) > 1 else None,
        rss_feed_url="feed.xml" if (out / "feed.xml").exists() else None,
    )

    html = template.render(**ctx)
    (out / "index.html").write_text(html, encoding="utf-8")
    (out / f"{date_str}.html").write_text(html, encoding="utf-8")

    if len(all_dates) > 1:
        _generate_archive(out, all_dates)

    return out / "index.html"


def _generate_archive(output_dir: Path, dates: list[str]) -> None:
    months: dict[str, list[str]] = {}
    for d in dates:
        key = d[:7]
        months.setdefault(key, []).append(d)

    month_blocks = []
    for ym in sorted(months, reverse=True):
        days = months[ym]
        links = "".join(
            f'<a href="{d}.html" class="day" data-date="{d}">{d[8:]}</a>'
            for d in sorted(days, reverse=True)
        )
        month_blocks.append(
            f'<div class="month" data-month="{ym}">'
            f'<h2>{ym}</h2>'
            f'<div class="days">{links}</div>'
            f'</div>'
        )

    body = "\n".join(month_blocks)
    html = f"""<!DOCTYPE html><html lang="zh-TW"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DailyScope Archive</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Noto+Sans+TC:wght@400;500;700&display=swap">
<style>
:root{{--bg:#f8f9fc;--surface:#fff;--fg:#111827;--fg2:#4b5563;--fg3:#9ca3af;--accent:#4f46e5;--accent-soft:#eef2ff;--accent-border:#c7d2fe;--border:#e5e7eb;--border2:#f3f4f6;--r:12px;--rs:8px;--sh:0 1px 3px rgba(0,0,0,.06)}}
@media(prefers-color-scheme:dark){{:root:not([data-theme="light"]){{--bg:#0b0f1a;--surface:#111827;--fg:#f3f4f6;--fg2:#d1d5db;--fg3:#6b7280;--accent:#818cf8;--accent-soft:#1e1b4b;--accent-border:#3730a3;--border:#1f2937;--border2:#1a2332;--sh:0 1px 3px rgba(0,0,0,.3);color-scheme:dark}}}}
:root[data-theme="dark"]{{--bg:#0b0f1a;--surface:#111827;--fg:#f3f4f6;--fg2:#d1d5db;--fg3:#6b7280;--accent:#818cf8;--accent-soft:#1e1b4b;--accent-border:#3730a3;--border:#1f2937;--border2:#1a2332;--sh:0 1px 3px rgba(0,0,0,.3);color-scheme:dark}}
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{background:var(--bg);color:var(--fg);font-family:'Inter','Noto Sans TC',-apple-system,sans-serif;line-height:1.65;-webkit-font-smoothing:antialiased}}
a{{color:var(--accent);text-decoration:none}}
.w{{max-width:600px;margin:0 auto;padding:40px 20px 60px}}
.hd{{display:flex;align-items:center;gap:12px;margin-bottom:8px}}
.hd .ico{{width:36px;height:36px;background:var(--accent);border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:1.1rem;color:#fff;flex-shrink:0}}
.hd h1{{font-size:1.4rem;font-weight:800;letter-spacing:-.02em}}
.hd h1 span{{color:var(--accent)}}
.sub{{color:var(--fg3);font-size:.85rem;margin-bottom:24px}}
.search-box{{position:relative;margin-bottom:28px}}
.search-box input{{width:100%;padding:10px 16px 10px 40px;border:1px solid var(--border);border-radius:var(--rs);background:var(--surface);color:var(--fg);font-size:.88rem;font-family:inherit;outline:none;transition:border-color .15s,box-shadow .15s}}
.search-box input:focus{{border-color:var(--accent-border);box-shadow:0 0 0 3px var(--accent-soft)}}
.search-box input::placeholder{{color:var(--fg3)}}
.search-box svg{{position:absolute;left:12px;top:50%;transform:translateY(-50%);width:18px;height:18px;color:var(--fg3);pointer-events:none}}
.month{{margin-bottom:24px}}
.month h2{{font-size:.9rem;font-weight:600;color:var(--fg2);margin-bottom:10px;padding-bottom:6px;border-bottom:1px solid var(--border)}}
.days{{display:flex;flex-wrap:wrap;gap:8px}}
.day{{display:inline-flex;align-items:center;justify-content:center;padding:8px 16px;background:var(--surface);border:1px solid var(--border);border-radius:var(--rs);font-size:.85rem;font-weight:500;color:var(--fg2);transition:all .15s;box-shadow:var(--sh)}}
.day:hover{{border-color:var(--accent-border);background:var(--accent-soft);color:var(--accent);transform:translateY(-1px)}}
.no-results{{text-align:center;padding:40px 20px;color:var(--fg3);font-size:.88rem;display:none}}
.back{{display:inline-flex;align-items:center;gap:6px;font-size:.85rem;font-weight:500;margin-bottom:20px}}
</style></head><body>
<div class="w">
  <a href="index.html" class="back">&larr; Back to latest</a>
  <div class="hd"><div class="ico">DS</div><h1>Daily<span>Scope</span> Archive</h1></div>
  <div class="sub">{len(dates)} digests</div>
  <div class="search-box">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
    <input type="text" id="search" placeholder="Search by date (e.g. 2026-12)" autocomplete="off">
  </div>
  <div id="archive">{body}</div>
  <div id="no-results" class="no-results">No matching dates found</div>
</div>
<script>
(function(){{
  var input = document.getElementById('search');
  var archive = document.getElementById('archive');
  var noResults = document.getElementById('no-results');
  input.addEventListener('input', function(){{
    var q = input.value.trim().toLowerCase();
    var months = archive.querySelectorAll('.month');
    var any = false;
    for (var i = 0; i < months.length; i++) {{
      var m = months[i];
      var days = m.querySelectorAll('.day');
      var vis = 0;
      for (var j = 0; j < days.length; j++) {{
        var show = !q || days[j].getAttribute('data-date').indexOf(q) !== -1;
        days[j].style.display = show ? '' : 'none';
        if (show) vis++;
      }}
      m.style.display = vis ? '' : 'none';
      if (vis) any = true;
    }}
    noResults.style.display = any ? 'none' : 'block';
  }});
}})();
</script>
</body></html>"""
    (output_dir / "archive.html").write_text(html, encoding="utf-8")
