# Design: a night dive down the page

This describes the earlier Flame Carbon 1.1.0 edition in `site/assets`.
The current [site](site/dist/index.html) uses finished assets in `site/dist/assets`.
See [third-party notices](THIRD_PARTY_NOTICES.md) for the terms of each edition.

This is the design of the project site under `site/`, built by
`tools/build_site.py`. The headline is “Give your AI a desktop.” The
illustration answers why: export a report, find a tool without clicking, or
test that Cancel works. The site replays Python memory events against an
illustrated editor. Its Documents folder is part of the example. No model
runs in the browser.

## Reading

An open-source systems project page for engineers and design-minded
developers, told as one descent from the surface to the sea floor.

- **Mood:** dark, bold and exact, like a poster of a night dive.
- **One picture per screen:** the first screen is a sun that melts into the sea
  over one large title, beside a working bench. Each later section is one depth
  zone. The last screen is the sea floor, where the name runs down to six divers.
- **You travel through it:** depth is told by dots. Near the surface the dots of
  the light stand close. Each zone has fewer, and at 25 m there are none. There
  the dots of the snow begin. The ground never changes colour.

## Design system

The site uses Flame Carbon 1.1.0 from
[Scuba Labs](https://github.com/scubamount/scuba-labs), commit
`7fb21ed8e1d85fc08fc3169337acd7305f3bdee5`. [`flame-carbon.json`](flame-carbon.json)
lists every file that comes from it, with its SHA-256: the tokens, two typefaces
with their licenses, the marks, the README header, the signal flags, and the shared
parts `drip.js` (lines that run), `diver.js` and `crew.js` with `crew.css` (the last
screen), `scene.js` with `scene.css` (scenes, the marker and the glow). Those copies are
not edited here. `site/assets/tokens.css` holds the
values, and `site/assets/site.css` uses them by name.
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) has the licenses.

## Colour

| Role | Token | Use |
|---|---|---|
| Canvas | `#080B0D` | One ground from the first pixel to the last, footer included |
| Surface, tile | `#22282D`, `#282D32` | Real parts only: the bench, code slabs, limit and figure cards |
| Text | `#FFFFFF`, `#CAD0D3` | Type, and data in the drawings |
| Divider, rule | `#8E9194`, `#525456` | The line around a part, and the line between rows |
| Flame | `#FF7839` | The sun and what runs from it, the second line of the title, the name at the end, the masks, the marker, the main action, the selected or current part, and living light |

- White is data. Flame is where you are: the current step, stage, row, card
  or depth.
- From 25 m down to the floor, the only Flame in the water is alive: the lure of
  the anglerfish and a few sparks.
- A picture is a print: white, ink and Flame in cells of 2 or 3 px, shaded with
  ordered dots. On Flame a picture prints ink. Behind words and behind the divers it
  is carbon `#3A4147`. The editor in the bench uses flat steps mixed from the tokens
  (`--carbon-2`, `--paper-2`).
- There are no gradients, no blur, no shadows and no round corners. The one glow, at
  the thermocline, is made of dots. Circles occur only in drawings.
- **The marker** is Flame behind two to five words, `<mark class="sc-mark">`, one in a
  paragraph. The scroll runs it over the words. It lies on what the visitor has to know.
  The text around it is `#CAD0D3`, and code and values beside it are `#8E9194`. In the
  generator, `[words]` makes one.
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

## The first screen

- **The sun** stands half in the water, cut by the swell. From the waterline down it
  runs in Flame lines. At rest they hang over the first line of the title and end
  where the second one starts, so the sun seems to pour into “a desktop.” The scroll
  pulls the lines longer, over all words and into the next part. Then they let go
  and the words are clean.
- **It stands still** meanwhile, for 1.2 windows, or 0.8 on a phone (`--stand`). Only
  then does the page start, softly. Without the melting sun it starts at once. The stand
  is a `transform` and the soft start a `translate`. Two scroll animations on one
  property leave the compositor, and then the screen shakes.
- **No line stays over a word.** When the scroll rests in the melt, the rest of it runs
  down by itself, in about a second. The page stays where it is.
- `initSun` in `site.js` draws it with `drip.js` on three canvases: the disc behind
  the surf, its lower half with lines behind the words, and lines over the words.
  `choose` finds a place for the pattern where the lines cover much of the title, but
  never half of a letter, and where few hang from the sides of the disc, so that it
  stays round. At rest they never cover small text or a control. Past the first screen
  the sun draws nothing.
- **The first school** swims across the sun, and there it prints ink. It is there
  twice: white behind the sun, and ink in a window that has the outline of the disc.
- **The sky** has seven stars, each a single cell. `--air` is the room between the
  menu and the surf. A tall window gives it more. `--sun` is the radius of the sun, and
  `--sunk` says how far its middle lies below the waterline. A large window has a
  larger sun, and the top edge crops it. Up to 1240 px the sun has sunk deeper, below
  the menu. Up to 980 px all of it stands there.
- **The dive boat** rides on the swell and flies SCUBADIVE in signal flags, from its
  bow over the mast to its stern. The flag for A also means “diver down”. The flags
  stay upright and square, and only the boat moves. In a narrow window it sails in
  front of the sun, and there red prints ink, also the mask of the diver at the stern.

## The water

- **Waterline (0 m):** three swells roll at different speeds. Each is a plate
  with an edge: grey, white and, in front, Flame.
- **Light:** one fan of shafts from above the top-left corner, in page coordinates:
  5 broad, 11 main and 11 fine shafts that swing with the swells. It is printed as
  ordered dots. The dots stand still on the grid of the screen while the light
  moves through them. A shaft is whole at 0 m. On the way down it frays into long
  blades (5 m), then into a few full needles (10 m), then into the last short ones
  (18 m). `FAN` and `BREAKUP` in `site.js` hold the numbers, and `INK` says how full
  each set is. Under the surface, lenses of light lie on a plane that recedes to the
  horizon.
- **How it is printed:** a WebGL canvas adds up the tones of all shafts, one value for
  each cell. Then each cell compares its tone with its own threshold. `quiet` makes a
  small picture of where the words are: around small text the dots thin out to
  nothing, and behind a heading they are carbon. Each zone shows its slice. Ten
  prints a second are enough, and nothing is printed when no light is on the screen.
  The words of the walkthrough stand still while the water goes up behind them, so the
  shader hears with each print where they are.
- **Without WebGL 2** the same fan is drawn as flat plates that the style sheet
  turns, with one Flame shaft among them.
- **The line that you follow down** hangs from the sun, on a wide screen in the middle
  between the words and the bench. It goes straight down behind the parts of the page
  and breaks up like the light: whole, then dashes, then needles, then points. It
  ends at 25 m. On a phone the depth bar at the right edge is that line.
- **Thermocline (10 m):** seven swells lie closer and closer together and slide
  against each other. One is Flame. The stack closes as it scrolls in. In a tall
  window there is more room between the stack and the heading.
- **Marine snow (from 25 m):** three layers of single cells and small clumps, far to
  near, that fall at their own pace. Each zone lays one more copy of the tiles over
  the last, so the snow gets denser with depth. The snow is never white: that
  belongs to the animals.
- **Bubbles:** 38 printed rings in six sizes, fewer with depth. They rise and sway by
  whole cells.

## The animals

Each animal is a print: a strip of pictures that shows one beat of its tail, its
wings or its bell. The large ones are solids from distance functions, lit from the
upper left like the divers. The small fish are drawn cell by cell. A margin of ink
keeps each one apart from the dots behind it. Each fish has a closed outline and an eye,
so that it reads at a glance.

| Depth | Animals |
|---|---|
| 0 m | Three schools of small fish. The first one crosses the sun in ink |
| 5 m | A Flame clownfish with white bands, a white reef fish with ink bands, two tangs, a school |
| 10 m | A sea turtle and a carbon school with white eyes |
| 18 m | A manta with white shoulders and a school |
| 25 m | Three jellyfish and lanternfish with white lights |
| 32 m | Two schools of lanternfish and a jellyfish |
| 40 m | An anglerfish whose lure lights its face in Flame, and two schools |

`SEA` in `site.js` says what lives in each zone, and where each animal is when
its zone first comes into view. The style sheet has the size of each picture.

- **Whole cells:** an animal moves by whole cells, sideways and up and down, so its
  dots stay sharp. A cell is a whole number of dots of the screen (`cellOf`), also at
  125% and 150%.
- **Open water:** each swimmer has a lane, a height at which no words run. So an
  animal is whole, or it passes behind a part that you can see: the bench, the
  editor, the gauge, a swell or a rock. The style sheet sets the lanes
  (`--lane-1`, `--lane-2` and so on) for each zone and window size. In the walkthrough
  they are above and below the words and the editor (`--above`, `--below`).
- **Between two sections** the page keeps water for them (`--foot`). The turtle
  and a school pass below First dive, the manta below the command list, the
  lanternfish below the module table and the evidence. Without motion or script
  nothing swims, and the sections close up.
- **Jellyfish** rise. From 1440 px they have the margin beside the text and the
  whole height of their zone. In narrower windows they rise in the open water
  below their section.
- **Schools** are long, flat streams. `stream()` keeps a good length between two
  fish, and a school bobs as one wave, so no two outlines cross.
- **Grounds:** words lie on canvas, so no bubble, no snow and no Flame crosses
  them while they are read. `initGrounds` lays one plate behind each block of
  words in the upper zones. Where words stand still, their plate does too. The style
  sheet does it for the step list and for the deep zones.

## The last screen

The sea floor at night, one scene from back to front:

1. Snow, a few Flame sparks and the far rocks.
2. SCUBADIVE in Flame over the full width, with lines from the feet of its letters.
   The scroll makes them longer.
3. The anglerfish. It swims between the letters and the divers.
4. Six divers with lit masks, one for each project. Each head follows the pointer, and
   each diver is a link. This project is marked.
5. The near rocks. They cover the lower bodies of the divers, never a face. On a phone
   the crew has two rows, and the first one stands on a ledge of its own.
6. The names of the projects, then the small footer.

The far rocks are carbon here, or their dots would run into white shoulders and hoses.
Rocks and divers are printed on one grid: the same cell, and a height in whole cells.
Name, divers and footer are one picture, and at the end of the page all of it is in the
window. Only a small phone shows the divers without the name. `--feet` is the height of
the footer, and `--free` is what the window has left for the divers and for the room above
their heads (`--between`). The gauge at the right edge keeps its own water. The crew is
only on the home page. The other pages end on the same rocks in white.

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
  “Simulated desktop”. The read-out keeps one height through all steps, so the
  first screen stands still while the demo plays.
- **Walkthrough (5 m):** the editor and the words beside it stand still, and four beats
  follow File, PDF, Save and Documents. First the whole desktop comes into view. Then
  the view closes in on File. The pointer and the view move together, even on the way
  back. The pointer presses Save before the folder opens. Sonar rings with bearings
  drift behind the editor, and the fish swim between the rings and the editor. The same
  four frames drive the HyperFrames export.
- **First dive (10 m):** a rail of steps and two code slabs with copy buttons. A link of
  the rail puts its step 96 px below the top edge, and the rail lights the step that
  stands there. The practice run has one name on this page: simulated.
- **Command language (18 m):** limit readouts beside a tabbed command list.
- **Session loop (25 m):** the request loop as a dive profile. One example goes through
  its four stages: the request, a command, the question in the terminal, the file. Then a
  bar for the length of each module. On a phone each module is a block with its bar over
  the whole width, so the list never moves sideways.
- **Evidence (32 m):** the identity ledger and four counted figures.
- **Logbook (40 m):** the wiki index. Pages go by their own headings.

## Scenes

A part that matters stands still while the page goes on, and the scroll plays it,
forward and backward. The scroll stays the browser's own.

| Scene | Holds | What the scroll does |
|---|---|---|
| First screen | 1.2 windows, 0.8 on a phone | The sun runs down over the words and is gone |
| Walkthrough | 2.55 | Four moves, at 0, 22, 44 and 66% of the way |
| Command language | 1.65 | Goes through the six command groups |
| Session loop | 1.45 | Ask, Plan, Review, Check. One marker goes from stage to stage |
| Evidence | 1.15, and 0.85 for the figures on a phone | The ledger lights up row by row, and the figures count |
| Logbook | 0.65 | The groups of the wiki arrive |

- **It rests on its result.** The last quarter of the walkthrough shows the file in
  Documents. First dive comes up over it without a second wait.
- **It catches up.** The picture follows the scroll at up to 2600 px in a second
  (`SPEED`). A jump shows the new place at once. On the way back the picture need
  not finish a move in the old direction first. `follower` in `site.js` does it with
  `chase` from `scene.js`. A test checks that somebody going through the page at
  2000 px in a second still sees each result whole.
- **It never stops half way.** After 150 ms at rest the scene finishes the move in
  hand, whether the view is closing in, a marker is running or a figure is counting.
  The page stays where it is, and the next move begins at the same place as before.
  A link leads to the start of a scene, and there its first move begins by itself.
- **The reader keeps the place.** When a phone is turned or the window gets another size,
  the page goes to the same place of the same part (`stay` in `scene.js`).
- **What has the keyboard focus is in sight.** On the way up First dive can cover the link
  below the editor. Then the page goes to where the walkthrough is clear.
- **First dive comes up over the walkthrough**, which still stands there. Dots of Flame
  glow above the first swell of its thermocline, and are gone when it has arrived. No
  other edge has this glow: in the deep the animals have the water between two parts.
  Where nothing stands still, First dive covers nothing, and the glow has ground of its own
  below the editor.
- **A deep section holds** when it fits in the window height minus 48 px, from 700 px
  width. A phone holds the walkthrough, the loop and the figures. Keep the type sizes of
  these sections in step with that limit.
- The first screen and the walkthrough stand still in windows from 620 px height, the
  lower scenes of the deep from 581 px. In a lower window, with less motion, without
  scripts and on paper nothing stands still, and every scene shows its end.

## Motion

- The three scenarios of the bench loop on load. Keep each action in view for
  2.4 seconds and each outcome for 3.2 seconds. The format menu shows for
  720 ms. Pause when visitors step, select a tab or reset. Never move keyboard
  focus during playback. Suspend the clock offscreen or when hidden. Play is
  always available.
- Hover takes 140 ms. Scroll scenes follow the scroll and never take it over.
- **Pause motion** in the header stops everything that loops: surf, boat, light,
  bubbles, animals, snow, thermocline and the bench. What follows the scroll goes
  on. The choice is kept in `scubadive-motion` and applied before the first paint.
  The bench keeps its own Play and Pause, so the demo can also play while the water
  rests.
- All loops are decorative, sit behind the content and take no pointer events.
  Animals pause offscreen. What moves on its own moves by transform, by opacity or
  from one picture of a strip to the next.
- With reduced motion there are no loops, bubbles, animals or reveals, no scene holds, and
  the first screen is a still print. So is the last one: its lines have their full
  length from the start. The light and the water stay as a still picture, and
  scrolling still selects each frame of the walkthrough. Without JavaScript all text
  and every section are there, with still prints of the sun and the crew. Without a
  graphics card the crew is a still print too, because its first draw would hold the
  page.
- In high contrast mode the prints go away, and each part has a plain ground.
- The pictures, the gauge, the sonar and the ascent warning are hidden from
  assistive technology, and the pointer goes through them.

## Pictures and film

- **Prints:** `tools/prints.js` draws the boat, the still sun, the rocks, the bubbles,
  every animal and the light of the film. `tools/render_prints.py` runs it in Chromium
  through Playwright and writes one small PNG for each, with one pixel for each cell.
  Those of the site are in `site/assets/prints`. Run it again after a change to
  `prints.js` or to the drawings in `tools/rocks`.
- **Rocks:** three layers that repeat every 640 cells. The nearer the layer, the
  denser its dots. The far layers rise behind the near one as the floor comes in.
- **Site card:** `site/assets/og-card.png` (1200x630) is the first screen: the sun,
  the boat, the title and the bench. `tools/render_og_card.py` renders it from
  `tools/og_card.html` with the scripts of the site. Render it again after a change
  to the style sheet, the scripts, the prints or the editor.
- **README header:** `docs/brand/github-header.png` comes from the design
  system.
- **Film:** `tools/export_walkthrough.py` writes the four beats as a 1280x720
  HyperFrames composition in one file. Each shot is deeper than the one before, with
  fewer dots of light and the animals of that depth.
