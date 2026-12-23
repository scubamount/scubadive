"""Export the site's four scroll scenes as a standalone HyperFrames composition."""

from __future__ import annotations

import argparse
import base64
import html
import re
from pathlib import Path

if __package__:
    from .build_site import ASSETS, WALKTHROUGH, build_bench, desktop_svg, two_lines
else:
    from build_site import ASSETS, WALKTHROUGH, build_bench, desktop_svg, two_lines

SECONDS = 3
TOOLS = Path(__file__).resolve().parent

# Each shot is deeper than the one before. What swims there, with its place in cells of 2 px.
WATER = {
    "export": '<div class="sun"></div>',
    "pdf": '<i class="critter clown" style="left:132px;top:566px"></i>'
    + "".join(
        f'<i class="critter minnow-{size}" style="left:{x}px;top:{y}px"></i>'
        for size, x, y in (("l", 96, 92), ("m", 150, 78), ("l", 204, 104), ("l", 128, 128), ("m", 186, 140), ("m", 248, 86), ("l", 262, 126))
    ),
    "name": '<i class="critter turtle" style="left:92px;top:514px"></i>',
    "documents": '<i class="critter ray" style="left:76px;top:478px"></i>',
}


def inline(css: str, folder: Path, kind: str) -> str:
    """The style sheet with its pictures or typefaces inside it. The film needs no other file."""
    def data(match: re.Match[str]) -> str:
        content = base64.b64encode((folder / match[1]).read_bytes()).decode("ascii")
        return f'url("data:{kind};base64,{content}")'

    return re.sub(rf'url\("((?:fonts|prints)/[\w-]+\.{kind.split("/")[1]})"\)', data, css)


def composition() -> str:
    steps = {s["view"]: s for s in build_bench()["scenarios"][0]["steps"]}
    css = "".join((ASSETS / name).read_text(encoding="utf-8") for name in ("tokens.css", "site.css"))
    fonts = ASSETS / "fonts"
    css = inline(inline(css, ASSETS, "font/woff2"), ASSETS, "image/png")
    light = base64.b64encode((TOOLS / "film-light.png").read_bytes()).decode("ascii")
    licenses = "\n".join(p.read_text(encoding="utf-8") for p in sorted(fonts.glob("*OFL.txt")))
    clips = []
    for i, (view, title, _) in enumerate(WALKTHROUGH):
        x, y = steps[view]["pointer"]
        clips.append(f'''<div id="shot-{i}" class="clip" data-start="{i * SECONDS}" data-duration="{SECONDS}"
          data-track-index="0" style="--x:{x}px;--y:{y}px;--start:{i * SECONDS}s;--shot:{i}">
          <div class="water">{WATER[view]}</div>
          <div><span class="folio">Scubadive</span><h1>{two_lines(title)}</h1>
          <p>Simulated desktop</p></div>
          <div class="viewport" data-view="{view}">{desktop_svg(f"shot{i}-")}</div>
        </div>''')
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Scubadive: export a report</title>
<style>
{css}
#film {{ position: relative; width: 1280px; height: 720px; background: var(--sc-canvas); }}
.clip {{ position: absolute; inset: 0; background: var(--sc-canvas); display: grid;
  grid-template-columns: 384px 716px; align-items: center; gap: 52px; padding: 48px 64px;
  animation: reveal .38s ease-out both; }}
@keyframes reveal {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: none; }} }}
.clip > * {{ position: relative; }}
.water {{ position: absolute; inset: 0; background: url("data:image/png;base64,{light}") 0 calc(var(--shot) * -720px) / 1281px 2880px; image-rendering: pixelated; }}
.water .critter {{ --cell: 2px; position: absolute; }}
.water .sun {{ left: 88px; top: -196px; bottom: auto; margin: 0; width: 342px; height: 342px; }}
.clip h1 {{ font-weight: var(--sc-display-weight); font-size: 68px; line-height: .9; letter-spacing: var(--sc-display-track);
  text-transform: uppercase; white-space: nowrap; margin: 22px 0 26px -.03em; }}
.clip p {{ margin: 0; color: var(--sc-muted); font-size: 24px; }}
.clip .folio {{ font-size: 20px; }}
.clip .viewport {{ outline: 1px solid var(--sc-divider); }}
.clip .demo-cursor {{ transform: translate(var(--x), var(--y)); }}
.clip * {{ animation: none !important; transition: none !important; }}
html[data-preview] .clip {{ animation-delay: var(--start); }}
</style><script>
// A standalone browser has no player to apply the clips’ start offsets.
if (window === window.top) document.documentElement.dataset.preview = "";
</script></head>
<body><div id="film" data-composition-id="scubadive" data-start="0" data-duration="{len(clips) * SECONDS}"
    data-width="1280" data-height="720" data-no-timeline>
    {"".join(clips)}
</div><template id="font-licenses">{html.escape(licenses)}</template></body></html>'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New HTML file to open in HyperFrames")
    with parser.parse_args().output.open("x", encoding="utf-8") as output:
        output.write(composition())
