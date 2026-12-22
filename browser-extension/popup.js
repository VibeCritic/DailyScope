const BASE_URL = "https://vibecritic.github.io/DailyScope/api";
const CACHE_KEY = "dailyscope_cache";

const CAT_COLORS = {
  "政治": "#3b82f6", "Politics": "#3b82f6",
  "科技": "#10b981", "Tech": "#10b981",
  "財經": "#f59e0b", "Finance": "#f59e0b",
  "生活": "#8b5cf6", "Life": "#8b5cf6",
  "國際": "#ef4444", "International": "#ef4444",
  "娛樂": "#ec4899", "Entertainment": "#ec4899",
  "社會": "#6366f1", "Society": "#6366f1",
  "體育": "#14b8a6", "Sports": "#14b8a6",
};

function todayStr() {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

document.getElementById("date").textContent = todayStr();

async function fetchDigest() {
  const url = `${BASE_URL}/${todayStr()}.json`;
  try {
    const resp = await fetch(url);
    if (!resp.ok) throw new Error(resp.status);
    const data = await resp.json();
    chrome.storage.local.set({ [CACHE_KEY]: data });
    return data;
  } catch {
    const result = await chrome.storage.local.get(CACHE_KEY);
    return result[CACHE_KEY] || null;
  }
}

function renderDigest(data) {
  const el = document.getElementById("digest");
  el.innerHTML = "";

  if (data.highlights) {
    const hl = document.createElement("div");
    hl.className = "highlights";
    hl.innerHTML = `<div class="highlights-label">Today's Highlights</div>${esc(data.highlights)}`;
    el.appendChild(hl);
  }

  if (data.categories) {
    for (const [cat, items] of Object.entries(data.categories)) {
      const sec = document.createElement("div");
      sec.className = "category";
      const color = CAT_COLORS[cat] || "#64748b";
      let html = `<div class="cat-header"><span class="cat-dot" style="background:${color}"></span><span class="cat-name">${esc(cat)}</span></div>`;
      for (const it of items) {
        const pct = Math.min(it.score || 0, 10) * 10;
        const link = it.link ? ` href="${esc(it.link)}" target="_blank" rel="noopener"` : "";
        html += `<div class="item">
          <a class="item-title"${link}>${esc(it.title)}</a>
          ${it.summary ? `<div class="item-summary">${esc(it.summary)}</div>` : ""}
          <div class="item-meta">
            <div class="score-bar"><div class="score-fill" style="width:${pct}%;background:${color}"></div></div>
            <span class="score-num">${it.score}/10</span>
            ${it.sources?.length ? `<span class="item-sources">${it.sources.map(esc).join(", ")}</span>` : ""}
          </div>
        </div>`;
      }
      sec.innerHTML = html;
      el.appendChild(sec);
    }
  }

  if (data.trends?.length) {
    const sec = document.createElement("div");
    sec.className = "section";
    sec.innerHTML = `<div class="section-title">Google Trends</div><div class="tags">${data.trends.map(t => `<span class="tag">${esc(t)}</span>`).join("")}</div>`;
    el.appendChild(sec);
  }

  if (data.ptt_hot?.length) {
    const sec = document.createElement("div");
    sec.className = "section";
    sec.innerHTML = `<div class="section-title">PTT Hot</div><div class="tags">${data.ptt_hot.map(t => `<span class="tag">${esc(t)}</span>`).join("")}</div>`;
    el.appendChild(sec);
  }
}

function esc(s) {
  if (!s) return "";
  const d = document.createElement("div");
  d.textContent = s;
  return d.innerHTML;
}

(async () => {
  const data = await fetchDigest();
  document.getElementById("loading").hidden = true;
  if (data && (data.highlights || data.categories)) {
    document.getElementById("digest").hidden = false;
    renderDigest(data);
  } else {
    document.getElementById("empty").hidden = false;
  }
})();
