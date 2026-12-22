#!/usr/bin/env bash
# Quick install script for DailyScope
# Usage: curl -fsSL https://raw.githubusercontent.com/VibeCritic/DailyScope/main/scripts/install.sh | bash

set -euo pipefail

REPO="VibeCritic/DailyScope"
INSTALL_DIR="${DAILYSCOPE_HOME:-$HOME/.dailyscope}"
BIN_DIR="${DAILYSCOPE_BIN:-$HOME/.local/bin}"

echo "DailyScope installer"
echo "===================="

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "Error: Python 3.10+ is required."
    echo "Install from https://python.org"
    exit 1
fi

PY_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
PY_MAJOR=$(echo "$PY_VERSION" | cut -d. -f1)
PY_MINOR=$(echo "$PY_VERSION" | cut -d. -f2)

if [ "$PY_MAJOR" -lt 3 ] || { [ "$PY_MAJOR" -eq 3 ] && [ "$PY_MINOR" -lt 10 ]; }; then
    echo "Error: Python 3.10+ required, found $PY_VERSION"
    exit 1
fi

echo "Found Python $PY_VERSION"

# Try pip install first (preferred)
if command -v pip3 &>/dev/null || command -v pip &>/dev/null; then
    PIP=${PIP:-$(command -v pip3 || command -v pip)}
    echo "Installing via pip..."
    $PIP install --user dailyscope 2>/dev/null || {
        echo "PyPI install failed, falling back to .pyz..."
        FALLBACK=1
    }
fi

if [ "${FALLBACK:-0}" = "1" ] || ! command -v dailyscope &>/dev/null; then
    echo "Downloading standalone .pyz..."
    mkdir -p "$INSTALL_DIR" "$BIN_DIR"

    LATEST=$(curl -fsSL "https://api.github.com/repos/$REPO/releases/latest" | \
             python3 -c "import sys,json; r=json.load(sys.stdin); print(r['tag_name'])")

    curl -fsSL "https://github.com/$REPO/releases/download/$LATEST/dailyscope.pyz" \
         -o "$INSTALL_DIR/dailyscope.pyz"

    # Create wrapper script
    cat > "$BIN_DIR/dailyscope" << 'WRAPPER'
#!/usr/bin/env bash
exec python3 "$HOME/.dailyscope/dailyscope.pyz" "$@"
WRAPPER
    chmod +x "$BIN_DIR/dailyscope"

    echo "Installed to $INSTALL_DIR/dailyscope.pyz"
    echo "Wrapper at $BIN_DIR/dailyscope"

    if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
        echo ""
        echo "Add to your PATH:"
        echo "  export PATH=\"$BIN_DIR:\$PATH\""
    fi
fi

echo ""
echo "Done! Try:"
echo "  dailyscope run --dry-run"
echo "  dailyscope sources"
echo ""
echo "Docs: https://github.com/$REPO"
