#!/usr/bin/env python3
"""Build Menzely's static, app-like website from Blogger data."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from menzely.catalog import SOURCED_PROPERTIES
from menzely.feed import fetch_posts
from menzely.render import generate_site


def load_catalogue() -> tuple[list[dict], str]:
    warning = ""
    try:
        live_posts = fetch_posts()
    except Exception as error:
        live_posts = []
        warning = str(error)
        print("Blogger feed is unavailable; retaining the sourced catalogue:", warning)

    merged: list[dict] = []
    seen = set()
    # Place current sourced market offers first so new visitors can discover them.
    # Owner-published Blogger posts are retained and appended; no source posts are deleted.
    for post in SOURCED_PROPERTIES:
        key = str(post.get("slug") or post.get("id") or post.get("title") or "").strip().lower()
        if key and key not in seen:
            merged.append(dict(post))
            seen.add(key)

    for post in live_posts:
        key = str(post.get("slug") or post.get("id") or post.get("title") or "").strip().lower()
        if key and key not in seen:
            merged.append(post)
            seen.add(key)

    return merged, warning


def main() -> int:
    posts, warning = load_catalogue()
    count = generate_site(posts, ROOT)
    print(f"Menzely build complete: {count} property cards generated.")
    print("All pages share one external CSS file and one external JavaScript file.")
    if warning:
        print("Warning: Blogger could not be refreshed; live listings may be older than the feed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
