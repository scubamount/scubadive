#!/usr/bin/env python3
"""Print the pictures of the site into site/assets/prints.

tools/prints.js draws them: the dive boat, the sun at rest, the rocks (from
tools/rocks), the bubbles and every animal, as strips of pictures that the style
sheet runs through. The light of the film goes into tools/film-light.png. Each file
has one pixel for each cell and four colours at most. The snow and the sparks come from
tools/flecks. As drawings they were painted again for each piece of the page, and that
was the most expensive thing on it. A picture is only copied.

Requires Playwright with Chromium installed; the generated PNG files are committed
so normal site builds and CI stay stdlib-only.
"""

from __future__ import annotations

import argparse
import re
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
OUTPUT = ROOT / "site" / "assets" / "prints"

# Nothing, ink, white, Flame, carbon and grey: the values of the tokens.
TONES = [bytes.fromhex(tone) for tone in ("080B0D", "080B0D", "FFFFFF", "FF7839", "3A4147", "8E9194")]


def print_png(width: int, height: int, cells: bytes) -> bytes:
    """A print in ink and white. Carbon or grey takes the place of Flame."""
    last = max(3, *cells)
    if last > 3 and {3, 4} & set(cells) - {last}:
        raise ValueError("a print has four colours at most")
    return png(width, height, bytes(min(cell, 3) for cell in cells), [*TONES[:3], TONES[last]])


def flecks(drawing: str) -> bytes:
    """A drawing that has only squares on whole pixels, each path in a colour of its own."""
    width, height = (int(re.search(rf"{side}='(\d+)'", drawing)[1]) for side in ("width", "height"))
    paths = re.findall(r"<path fill='#(\w{6})' d='([^']+)'/>", drawing)
    cells = bytearray(width * height)
    for tone, (_, squares) in enumerate(paths, 1):
        for x, y, side in (map(int, square) for square in re.findall(r"M(\d+) (\d+)h(\d+)", squares)):
            for row in range(y, min(y + side, height)):
                cells[row * width + x:row * width + min(x + side, width)] = bytes([tone]) * (min(x + side, width) - x)
    tones = [bytes.fromhex(tone) for tone, _ in paths]
    return png(width, height, bytes(cells), [TONES[0], *tones, *[TONES[0]] * (3 - len(tones))])


def png(width: int, height: int, cells: bytes, tones: list[bytes]) -> bytes:
    """A palette PNG with two bits for each cell. The first of the four colours is nothing."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    rows = bytearray()
    for y in range(height):
        row = cells[y * width:(y + 1) * width] + bytes(-width % 4)
        rows.append(0)
        rows += bytes(row[x] << 6 | row[x + 1] << 4 | row[x + 2] << 2 | row[x + 3] for x in range(0, len(row), 4))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 2, 3, 0, 0, 0))
        + chunk(b"PLTE", b"".join(tones))
        + chunk(b"tRNS", b"\x00\xff\xff\xff")
        + chunk(b"IDAT", zlib.compress(bytes(rows), 9))
        + chunk(b"IEND", b"")
    )


def main() -> int:
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", help="Path to an installed Chromium or Chrome executable")
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for source in sorted((TOOLS / "flecks").glob("*.svg")):
        (OUTPUT / f"{source.stem}.png").write_bytes(flecks(source.read_text(encoding="utf-8")))
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.browser, headless=True)
        page = browser.new_page()
        page.add_script_tag(content=(TOOLS / "prints.js").read_text(encoding="utf-8"))

        def save(name: str, call: str, *given: str, folder: Path = OUTPUT) -> None:
            picture = page.evaluate(
                f"async given => {{ const {{ w, h, cells }} = await {call}; return [w, h, Array.from(cells)]; }}", list(given)
            )
            width, height, cells = picture
            data = print_png(width, height, bytes(cells))
            (folder / f"{name}.png").write_bytes(data)
            print(f"{name}: {width} x {height} cells, {len(data):,} bytes")

        save("boat", "prints.boat()")
        save("boat-sun", "prints.boat(true)")
        save("sun", "prints.sun()")
        save("film-light", "prints.light()", folder=TOOLS)  # only the film uses it
        layers = page.evaluate("prints.layers")
        for source in sorted((TOOLS / "rocks").glob("*.svg")):
            drawing = source.stem, source.read_text(encoding="utf-8")
            save(source.stem, "prints.rocks(...given)", *drawing)
            if source.stem in layers:
                save(f"{source.stem}-crew", "prints.rocks(...given).then(prints.dim)", *drawing)
        for name in page.evaluate("prints.names"):
            save(name, "prints.strip(...given)", name)
        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
