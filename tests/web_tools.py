"""Marks tests that need Node.js + TF.js (and optionally headless Chromium).

They carry the ``web`` marker: pull requests run ``pytest -m "not web"`` for fast feedback, and
merges to main run them (CI job ``web-and-docker``). Locally they are skipped when the tools
are missing; with ``REQUIRE_WEB_TESTS=1`` (set in CI) they never skip, so a missing tool fails
the build instead of silently passing.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _has_node() -> bool:
    return shutil.which("node") is not None and (ROOT / "web/node_modules/@tensorflow").exists()


def _has_chromium() -> bool:
    caches = ("Library/Caches/ms-playwright", ".cache/ms-playwright", "AppData/Local/ms-playwright")
    return (ROOT / "web/node_modules/playwright").exists() and any(
        any((Path.home() / c).glob("chromium*")) for c in caches
    )


def web_test(browser: bool = False):
    """Decorator: ``web`` marker, skipped without the tools unless REQUIRE_WEB_TESTS=1."""
    available = _has_node() and (_has_chromium() if browser else True)
    required = os.environ.get("REQUIRE_WEB_TESTS") == "1"
    reason = "needs Node.js and `npm ci` in web/" + (
        " and `npx playwright install chromium`" if browser else ""
    )
    skip = pytest.mark.skipif(not available and not required, reason=reason)

    def decorate(fn):
        return pytest.mark.web(skip(fn))

    return decorate
