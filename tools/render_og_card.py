#!/usr/bin/env python3
"""Render the 1200x630 Open Graph card into site/assets/og-card.png.

The card uses the parts of the site: its style sheet, badge, simulated editor,
the first request with its command, and the turtle from site.js.

Requires Playwright with Chromium installed; the generated PNG is committed so
normal site builds and CI stay stdlib-only.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

if __package__:
    from .build_site import ASSETS, badge_svg, build_bench, desktop_svg
else:
    from build_site import ASSETS, badge_svg, build_bench, desktop_svg

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "tools" / "og_card.html"
OUTPUT = ASSETS / "og-card.png"


def sprite(kind: str, width: int) -> str:
    """One animal from the script of the site."""
    found = re.search(rf"{kind}: \{{\s*box: \"([\d ]+)\",\s*body: '([^']+)'", (ASSETS / "site.js").read_text(encoding="utf-8"))
    if not found:
        raise RuntimeError(f"No {kind} in site.js")
    *_, w, h = map(int, found[1].split())
    return f'<svg class="critter {kind}" viewBox="{found[1]}" style="--w:{width}px;--r:{h / w:.3f}">{found[2]}</svg>'


def main() -> int:
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", help="Path to an installed Chromium or Chrome executable")
    args = parser.parse_args()
    with sync_playwright() as p:
        scenario = build_bench()["scenarios"][0]
        step = next(s for s in scenario["steps"] if s["view"] == "export")
        browser = p.chromium.launch(executable_path=args.browser, headless=True)
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1,
                                reduced_motion="reduce")
        page.goto(TEMPLATE.as_uri())
        page.locator(".name").evaluate("(el, icon) => el.insertAdjacentHTML('afterbegin', icon)", badge_svg())
        page.locator("#request").evaluate("(el, text) => { el.textContent = text; }", scenario["prompt"])
        page.locator(".bench-readout code").evaluate("(el, text) => { el.textContent = text; }", step["actions"][0]["command"])
        page.locator(".viewport").evaluate("(el, svg) => el.insertAdjacentHTML('afterbegin', svg)", desktop_svg())
        page.locator(".sealife").evaluate("(el, svg) => { el.innerHTML = svg; }", sprite("turtle", 176))
        page.evaluate("document.fonts.ready")
        if not page.evaluate("""() =>
            document.documentElement.scrollWidth === 1200 &&
            document.documentElement.scrollHeight === 630 &&
            document.querySelector('.export-option').getBoundingClientRect().width > 0 &&
            document.querySelector('h1').getBoundingClientRect().height < 180 &&
            document.querySelector('.bench').getBoundingClientRect().bottom < 620 &&
            [...document.fonts].filter(f => f.status === 'loaded').length >= 2
        """):
            raise RuntimeError("Check card layout and local fonts before rendering")
        page.screenshot(path=str(OUTPUT), type="png")
        browser.close()
    print(f"wrote {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
