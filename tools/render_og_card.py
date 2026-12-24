#!/usr/bin/env python3
"""Render the 1200x630 Open Graph card into site/assets/og-card.png.

The card is the first screen of the site: its style sheet, its scripts for the
light and the sun, the boat with its flags, the badge, the simulated editor and the
first request with its command.

Requires Playwright with Chromium installed; the generated PNG is committed so
normal site builds and CI stay stdlib-only.
"""

from __future__ import annotations

import argparse
from pathlib import Path

if __package__:
    from .build_site import ASSETS, badge_svg, build_bench, desktop_svg, dressed_line
else:
    from build_site import ASSETS, badge_svg, build_bench, desktop_svg, dressed_line

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ASSETS / "og-card.png"
BASE = "http://127.0.0.1/"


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
        # Modules load over HTTP only, so the files of the repository answer here.
        page.route("**/*", lambda route: route.fulfill(path=ROOT / route.request.url.removeprefix(BASE)))
        page.goto(BASE + "tools/og_card.html")
        page.locator(".name").evaluate("(el, icon) => el.insertAdjacentHTML('afterbegin', icon)", badge_svg())
        page.locator("#request").evaluate("(el, text) => { el.textContent = text; }", scenario["prompt"])
        page.locator(".bench-readout code").evaluate("(el, text) => { el.textContent = text; }", step["actions"][0]["command"])
        page.locator(".viewport").evaluate("(el, svg) => el.insertAdjacentHTML('afterbegin', svg)", desktop_svg())
        page.locator(".boat").evaluate("(el, flags) => { el.innerHTML = flags; }", dressed_line("SCUBADIVE"))
        page.locator(".sealife.on-sun > div").evaluate("el => el.append(document.querySelector('.school').cloneNode(true))")
        page.evaluate("document.fonts.ready")
        page.wait_for_selector(".has-print.has-sun .sun-fall")
        page.evaluate("window.dispatchEvent(new Event('resize'))")
        page.wait_for_timeout(600)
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
