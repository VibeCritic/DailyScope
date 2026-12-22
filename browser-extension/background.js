const BASE_URL = "https://vibecritic.github.io/DailyScope/api";
const CACHE_KEY = "dailyscope_cache";
const ALARM_NAME = "dailyscope-refresh";

function todayStr() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

async function refreshData() {
  try {
    const resp = await fetch(`${BASE_URL}/${todayStr()}.json`);
    if (!resp.ok) return;
    const data = await resp.json();
    await chrome.storage.local.set({ [CACHE_KEY]: data });
    const count = data.categories ? Object.keys(data.categories).length : 0;
    if (count > 0) {
      chrome.action.setBadgeText({ text: String(count) });
      chrome.action.setBadgeBackgroundColor({ color: "#3b82f6" });
    }
  } catch {
    // Network error — keep cached data
  }
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.alarms.create(ALARM_NAME, { periodInMinutes: 360 });
  refreshData();
});

chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === ALARM_NAME) refreshData();
});
