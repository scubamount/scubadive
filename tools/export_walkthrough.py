"""Export the site's four scroll scenes as a standalone HyperFrames composition."""

from __future__ import annotations

import argparse
import base64
import html
from pathlib import Path

if __package__:
    from .build_site import ASSETS, WALKTHROUGH, build_bench, desktop_svg, two_lines
else:
    from build_site import ASSETS, WALKTHROUGH, build_bench, desktop_svg, two_lines

SECONDS = 3


def composition() -> str:
    steps = {s["view"]: s for s in build_bench()["scenarios"][0]["steps"]}
    css = "".join((ASSETS / name).read_text(encoding="utf-8") for name in ("tokens.css", "site.css"))
    fonts = ASSETS / "fonts"
    for font in sorted(fonts.glob("*.woff2")):
        data = base64.b64encode(font.read_bytes()).decode("ascii")
        css = css.replace(f"fonts/{font.name}", f"data:font/woff2;base64,{data}")
    licenses = "\n".join(p.read_text(encoding="utf-8") for p in sorted(fonts.glob("*OFL.txt")))
    clips = []
    for i, (view, title, _) in enumerate(WALKTHROUGH):
        x, y = steps[view]["pointer"]
        clips.append(f'''<div id="shot-{i}" class="clip" data-start="{i * SECONDS}" data-duration="{SECONDS}"
          data-track-index="0" style="--x:{x}px;--y:{y}px;--start:{i * SECONDS}s">
          <div><span class="folio">Scubadive / {i+1:02d}</span><h1>{two_lines(title)}</h1>
          <p>Simulated desktop</p></div>
          <div class="viewport" data-view="{view}">{desktop_svg(f"shot{i}-")}</div>
        </div>''')
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Scubadive / Export a report</title>
<style>
{css}
#film {{ position: relative; width: 1280px; height: 720px; background: var(--sc-canvas); }}
.clip {{ position: absolute; inset: 0; background: var(--sc-canvas); display: grid;
  grid-template-columns: 384px 716px; align-items: center; gap: 52px; padding: 48px 64px;
  animation: reveal .38s ease-out both; }}
@keyframes reveal {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: none; }} }}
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
