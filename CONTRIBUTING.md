# Contributing to DailyScope

Thank you for your interest in contributing! Here's how you can help:

## Quick Start

```bash
git clone https://github.com/VibeCritic/DailyScope.git
cd DailyScope
pip install -e ".[dev]"
python -m dailyscope run --dry-run
```

## Ways to Contribute

- **Add a new news source**: Add an `RSSSource` entry in `src/dailyscope/crawler/rss.py`
- **Add a notification channel**: Create a new module in `src/dailyscope/notify/`
- **Improve extractors**: Better full-text extraction for existing sources
- **Add region support**: Create a new YAML file in `config/sources/` for your region
- **Improve the dashboard**: Enhance `templates/dashboard.html`
- **Fix bugs**: Check the Issues tab
- **Translations**: Add README in other languages

## Adding a News Source

1. Find the RSS/Atom feed URL for the news outlet
2. Write a full-text extractor function (inspect the HTML structure)
3. Add a new `RSSSource(...)` entry to `TAIWAN_SOURCES` in `rss.py`
4. Test: `python -m dailyscope run --dry-run`

## Code Style

- Python 3.10+, type hints encouraged
- Format with `ruff format`, lint with `ruff check`
- Keep it simple — no unnecessary abstractions

## Pull Requests

1. Fork → branch → commit → PR
2. Describe what you changed and why
3. Test locally before submitting

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
