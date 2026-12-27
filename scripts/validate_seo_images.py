#!/usr/bin/env python3
"""Build Hugo and sanity-check listing markup + deferred scripts."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"


def main() -> int:
    print("Running hugo --minify ...")
    subprocess.run(["hugo", "--minify"], cwd=ROOT, check=True)

    home = (PUBLIC / "index.html").read_text(encoding="utf-8", errors="replace")
    sample_post = next(PUBLIC.glob("manual-de-sobrevivencia-no-mundo-invertido/index.html"), None)
    failures: list[str] = []

    if 'srcset=' not in home:
        failures.append("Home listing: missing srcset on at least one card thumbnail")
    if not re.search(
        r'<img[^>]+srcset=[^>]+width=(?:\"\d+\"|\d+)[^>]+height=(?:\"\d+\"|\d+)',
        home,
    ):
        failures.append("Home listing: missing width/height on listing img")
    if "OneSignalSDK.page.js" in home.split("</head>")[0]:
        failures.append("Head still loads OneSignal synchronously")
    if "adsbygoogle.js" in home.split("</head>")[0]:
        failures.append("Head still loads AdSense synchronously")
    if "deferred-third-party" not in home and "requestIdleCallback" not in home:
        failures.append("Deferred third-party loader not present in HTML")

    if sample_post:
        post_html = sample_post.read_text(encoding="utf-8", errors="replace")
        if 'id="cover-image"' in post_html and "srcset=" not in post_html:
            failures.append("Post cover: missing srcset")
        if 'sizes="32x32"' not in post_html and "favicon-32x32" not in post_html:
            failures.append("Post head: favicon-32x32 link missing")

    if failures:
        for f in failures:
            print("FAIL:", f)
        return 1

    print("OK: listing srcset/dimensions, deferred scripts, sample post cover/favicon checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())