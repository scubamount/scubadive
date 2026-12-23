# Design: a night dive down the page

This is the design of the project site under `site/`, built by
`tools/build_site.py`. The headline is “Give your AI a desktop.” The
illustration answers why: export a report, find a tool without clicking, or
test that Cancel works. The site replays Python memory events against an
illustrated editor. Its Documents folder is part of the example. No model
runs in the browser.

## Reading

An open-source systems project page for engineers and design-minded
developers, told as one descent from the surface to the sea floor.

- **Mood:** calm, dark and exact, like a dive computer at night.
- **One idea per screen:** the first screen pairs one large title with a
  working bench. Each later section is one depth zone.
- **You travel through it:** depth is told by light, line, density and life.
  The ground never changes colour.

## Design system

The site uses Flame Carbon 1.0.1 from
[Scuba Labs](https://github.com/scubamount/scuba-labs), commit
`2dabed08d885f52d3b30832715660377ec4f84fd`. [`flame-carbon.json`](flame-carbon.json)
lists every file that comes from it, with its SHA-256: the tokens, two
typefaces with their licenses, the marks and the README header. Those copies
are not edited here. `site/assets/tokens.css` holds the values, and
`site/assets/site.css` uses them by name.

## Colour

| Role | Token | Use |
|---|---|---|
| Canvas | `#080B0D` | One ground from the first pixel to the last, footer included |
| Surface, tile | `#22282D`, `#282D32` | Real parts only: the bench, code slabs, limit and figure cards |
| Text | `#FFFFFF`, `#CAD0D3` | Type, and data in the drawings |
| Divider, rule | `#8E9194`, `#525456` | The line around a part, and the line between rows |
| Flame | `#FF7839` | The second line of the title, the main action, the selected or current part, and living light |

- White is data. Flame is where you are: the current step, stage, row, card
  or depth.
- From 25 m down, the only Flame in the water is alive: the lure of the
  anglerfish and a few sparks near the floor.
- The drawings use flat steps mixed from the tokens (`--carbon-1`,
  `--carbon-2`, `--paper-2`, `--ember`, `--light-1` to `--light-3`). There are
  no gradients, no glow, no blur, no shadows and no round corners. Circles
  occur only in drawings.
- Text that waits for its turn is `#8E9194`, 6.2:1 on canvas. No text is below
  4.5:1.

## Type

- **Host Grotesk** for display and prose. Display type is uppercase at weight
  750 with -0.045em tracking. `open_pairs()` in the generator gives the pairs
  that would touch, such as K T and L A, a little more room.
- Every section head has two lines. The bar in the generator's text marks the
  break, for example `One command|per line.`
- **Martian Mono** for commands, readouts and short labels, 13 px. It is never
  used for sentences.
- Neither typeface has box-drawing characters. A text diagram keeps the
  reader's system mono.

## The water

- **Header:** calm air with a low flat sun on wide screens.
- **Waterline (0 m):** three swells roll at different speeds. Each is a plate
  with an edge: grey, white and, in front, Flame. This is the strongest line on
  the page. Under it, flat lenses of light move on a plane in perspective.
- **Light:** one fan of shafts from a sun above the top-left corner, in page
  coordinates: 5 broad, 11 main and 11 fine shafts that swing with the swells.
  Each zone above 25 m draws its own slice of the same fan, so the shafts line
  up across sections. A shaft is a flat plate with hard edges. It is whole at
  0 m and breaks up on the way down: long pieces at 5 m, short pieces at 10 m,
  the last flecks at 18 m, nothing from 25 m. `BREAKUP` in `site.js` holds the
  numbers.
- **One Flame shaft:** one of the main shafts is narrow and Flame. It is the
  light that you follow down. It breaks up the same way and passes behind the
  words.
- **Thermocline (10 m):** seven swells lie closer and closer together and slide
  against each other. One is Flame. The stack closes as it scrolls in.
- **Marine snow (from 25 m):** three layers of flat flecks, far to near, fall at
  their own pace. Each zone lays one more copy of the tiles over the last, so
  the snow gets denser with depth.
- **Sea floor:** three layers of rock, drawn as cut stone with a lit top, front
  faces and a hatched side. The far layers rise behind the near one as the
  floor comes in.
- **Bubbles:** 38 rings, fewer with depth.

## The animals

The script draws them as flat plates. Each part has a class that says what it
is: `plate`, `shade`, `hollow`, `edge`, `line`, `hatch`, `white`. The style
sheet gives the colours. An edge is 1.2 to 1.6 px at every size.

| Depth | Animals |
|---|---|
| 0 m | Three schools of small fish |
| 5 m | A Flame clownfish with a white band, a carbon reef fish, two tangs, a school |
| 10 m | A sea turtle, 190 px, and a dark school |
| 18 m | A manta, 260 px, and a dark school |
| 25 m | Three jellyfish, 50 to 100 px, and lanternfish with white lights |
| 32 m | Two schools of lanternfish and a jellyfish |
| 40 m | An anglerfish, 230 px, with a lit Flame lure and thin rings, and two schools |

They swim behind the content. Words keep a ground of canvas, so nothing
crosses text while it is read: `initGrounds` lays a small plate behind each
piece of text in the upper zones, and the style sheet does it in the zones that
pin. The anglerfish keeps to the open water between the last words and the rock
(`--open-water`), so its light stays in sight. `--life` draws all animals
smaller on small screens.

## The sections

- **Depth tags:** every home section has a tag (`00 m` to `40 m`) and a
  `data-depth` attribute. When a section comes in, the square on its tag pings,
  its rule draws in and its depth counts up from the zone above.
- **Gauge:** from 1380 px a fixed instrument at the right edge shows the depth,
  a scale from 0 to 40 m and the pressure (`1 + depth / 10`). It reads the depth
  at a line 32% from the top of the window. It names each zone for a moment.
  Scroll up fast and it says “Ascend slowly”. Narrower screens get a 4 px bar.
- **Bench:** one surface panel with one line around it. The editor inside is a
  small poster of the palette: white and grey paper, carbon sea, Flame sun,
  black whale tail, Flame selection with black text. It is always labelled
  “Simulated desktop”.
- **Walkthrough (5 m):** the editor stays in view while four beats follow File,
  PDF, Save and Documents. Sonar rings with bearings drift behind it. The same
  four frames drive the HyperFrames export.
- **Get started (10 m):** a rail of steps and two code slabs with copy buttons.
- **Command language (18 m):** limit readouts beside a tabbed command list.
- **Inside (25 m):** the request loop as a dive profile, then a bar for the
  length of each module.
- **Evidence (32 m):** the identity ledger and four counted figures.
- **Logbook (40 m):** the wiki index. Pages go by their own headings.
- **Holds:** the last four sections pin in mid-screen for 1.1, 1.3, 1.5 and 1.0
  window heights while the scroll plays their content. A part pins only when it
  fits in the window height minus 48 px, from 700 px width. Keep the type sizes
  of these sections in step with that limit.

## Motion

- The three scenarios of the bench loop on load. Keep each action in view for
  2.4 seconds and each outcome for 3.2 seconds. The format menu shows for
  720 ms. Pause when visitors step, select a tab or reset. Never move keyboard
  focus during playback. Suspend the clock offscreen or when hidden. Play is
  always available.
- Hover takes 140 ms. Scroll scenes follow the scroll and never take it over.
- **Pause motion** in the header stops everything that loops: surf, light,
  bubbles, animals, snow and thermocline. The choice is kept in
  `scubadive-motion` and applied before the first paint. The bench keeps its
  own Pause.
- All loops are decorative, sit behind the content and take no pointer events.
  Animals pause offscreen. Only transform and opacity animate.
- With reduced motion there are no loops, bubbles, animals, holds or reveals.
  The light and the water stay as a still picture, and scrolling still selects
  each frame of the walkthrough. Without JavaScript all text and every section
  are there.
- The gauge, the sonar and the ascent warning are hidden from assistive
  technology.

## Pictures and film

- **Site card:** `site/assets/og-card.png` (1200x630) shows the title and the
  bench. `tools/render_og_card.py` renders it from `tools/og_card.html` with
  Playwright. Render it again after a change to the style sheet, the editor or
  the turtle.
- **README header:** `docs/brand/github-header.png` comes from the design
  system.
- **Film:** `tools/export_walkthrough.py` writes the four beats as a 1280x720
  HyperFrames composition.
- **Rocks:** `floor-far.svg`, `floor-mid.svg` and `floor-near.svg` repeat every
  1920 px.
