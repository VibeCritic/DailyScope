# DailyScope Chrome Extension

Displays today's AI-generated Taiwan news digest in a browser popup.

## Install (Developer Mode)

1. Open `chrome://extensions`
2. Enable **Developer mode** (top-right toggle)
3. Click **Load unpacked**
4. Select this `browser-extension/` folder

## How It Works

- Opens a popup with today's categorized news digest
- Fetches data from DailyScope's GitHub Pages JSON API
- Caches locally so it works offline after the first load
- Refreshes automatically every 6 hours
- Badge shows the number of active categories

## Custom Icons

The included icons are simple blue circles. To use custom icons, replace `icons/icon16.png`, `icons/icon48.png`, and `icons/icon128.png` with your own designs.
