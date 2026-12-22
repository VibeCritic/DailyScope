#!/usr/bin/env python3
"""Build a standalone .pyz (zipapp) for DailyScope.

Usage:
    python scripts/build_standalone.py

Produces: dist/dailyscope.pyz
Run with: python dailyscope.pyz run
"""

import os
import shutil
import subprocess
import sys
import zipapp
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
STAGING = ROOT / "dist" / "_staging"


def main() -> None:
    DIST.mkdir(exist_ok=True)
    if STAGING.exists():
        shutil.rmtree(STAGING)
    STAGING.mkdir()

    # Copy source package
    shutil.copytree(ROOT / "src" / "dailyscope", STAGING / "dailyscope")

    # Copy config templates
    shutil.copytree(ROOT / "config", STAGING / "config")
    shutil.copytree(ROOT / "templates", STAGING / "templates")

    # Install minimal deps into staging
    deps = ["requests", "beautifulsoup4", "lxml", "pyyaml", "jinja2"]
    subprocess.check_call([
        sys.executable, "-m", "pip", "install",
        "--target", str(STAGING),
        "--no-deps", "--quiet",
        *deps,
    ])

    # Create __main__.py entry point
    main_py = STAGING / "__main__.py"
    main_py.write_text(
        "from dailyscope.__main__ import main\nmain()\n",
        encoding="utf-8",
    )

    output = DIST / "dailyscope.pyz"
    zipapp.create_archive(
        STAGING,
        target=output,
        interpreter="/usr/bin/env python3",
        compressed=True,
    )

    shutil.rmtree(STAGING)
    size_mb = output.stat().st_size / 1024 / 1024
    print(f"Built: {output} ({size_mb:.1f} MB)")
    print(f"Run:   python {output.name} run")


if __name__ == "__main__":
    main()
