.PHONY: install dev test lint fix run dry-run standalone clean build publish

# --- Install ---
install:
	pip install -e .

dev:
	pip install -e ".[dev,all-ai]"

# --- Quality ---
test:
	python -m pytest tests/ -v

lint:
	ruff check src/ tests/

fix:
	ruff check --fix src/ tests/

# --- Run ---
run:
	python -m dailyscope run

dry-run:
	python -m dailyscope run --dry-run

preview:
	python -m dailyscope preview

# --- Build ---
build:
	python -m build

standalone:
	@echo "Building standalone .pyz..."
	python scripts/build_standalone.py
	@echo "Done: dist/dailyscope.pyz"

# --- Publish ---
publish: build
	twine upload dist/*

# --- Clean ---
clean:
	rm -rf dist/ build/ *.egg-info src/*.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
