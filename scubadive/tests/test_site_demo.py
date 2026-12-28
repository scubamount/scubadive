import hashlib
import html
import json
import os
import re
import shlex
import struct
import zlib
from pathlib import Path

import pytest

from scubadive.cli import main
from tools import build_site


def test_export_reaches_documents_only_after_save():
    data = build_site.build_bench()
    export, guide, check = data["scenarios"]
    assert [s["title"] for s in (export, guide, check)] == [
        "Export a PDF",
        "Find a button",
        "Test a dialog",
    ]
    assert export["prompt"] == "Export this report as a PDF and save it to Documents."
    steps = export["steps"]
    assert [s["view"] for s in steps] == [
        "file",
        "export",
        "pdf",
        "name",
        "saved",
        "documents",
    ]
    assert [s["files"] for s in steps] == [
        [],
        [],
        [],
        [],
        ["Reef survey.pdf"],
        ["Reef survey.pdf"],
    ]
    assert steps[-1]["result"] == "Verified: Reef survey.pdf is in Documents."
    assert all(
        r["receipt"]["evidence"] == "simulated" for s in steps for r in s["actions"]
    )


def test_visual_assistance_never_clicks_or_changes_the_report():
    guide = build_site.build_bench()["scenarios"][1]
    assert [s["view"] for s in guide["steps"]] == ["toolbar", "chart", "hint"]
    assert all(not s["files"] for s in guide["steps"])
    assert [r["receipt"]["action"] for s in guide["steps"] for r in s["actions"]] == [
        "rect",
        "circle",
        "label",
    ]


def test_cancel_checks_an_empty_folder_without_export():
    check = build_site.build_bench()["scenarios"][2]
    assert [s["view"] for s in check["steps"]] == [
        "export",
        "pdf",
        "name",
        "cancelled",
        "empty",
    ]
    assert all(not s["files"] for s in check["steps"])
    assert check["steps"][-1]["result"] == "Passed: Cancel left Documents empty."


def test_setup_command_matches_replay(tmp_path, monkeypatch, capsys):
    page = build_site.build_site_outputs()["index.html"].decode()
    snippet = re.search(r'<pre id="cmd-exec"><code>(.*?)</code>', page)
    assert snippet
    args = shlex.split(html.unescape(snippet[1]))
    assert args == [
        "python3",
        "-m",
        "scubadive",
        "exec",
        "--platform",
        "memory",
        r"move 92,60\nclick 92,60\nclick 126,165\nclick 296,165\ntext Reef survey\nclick 431,252\nclick 552,73",
    ]
    config = tmp_path / "empty.toml"
    config.write_text("")
    monkeypatch.setenv("SCUBADIVE_CONFIG", str(config))
    assert main(args[3:]) == 0
    lines = capsys.readouterr().out.splitlines()
    match = re.search(r'<script id="bench-data"[^>]*>(.*?)</script>', page)
    assert match
    trace = json.loads(match[1])["scenarios"][0]
    actions = [r for s in trace["steps"] for r in s["actions"]]
    for line, action in zip(lines, actions, strict=True):
        status, command, detail = line.split("\t")
        row = action["receipt"]
        assert (status, command) == ("ok", action["command"])
        assert build_site._rounded(json.loads(detail)) == {
            **action["detail"],
            "effect": row["effect"],
            "evidence": row["evidence"],
        }
        assert f"{row['effect']} {row['evidence']}" in page
    assert '4</span><span class="label">OS adapters' in page


def test_share_card_uses_the_desktop_illustration():
    outputs = build_site.build_site_outputs()
    page = outputs["index.html"].decode()
    assert build_site.desktop_svg() in page
    assert (
        "Give your AI" in page and "Watch it work" in page and "Run it yourself" in page
    )
    assert "One lands" not in page
    png = (build_site.PACKED / "og-card.png").read_bytes()
    assert struct.unpack(">II", png[16:24]) == (1280, 640)
    # A new card has a new address.
    name = f"assets/og-card-{hashlib.sha256(png).hexdigest()[:12]}.png"
    assert outputs[name] == png
    assert page.count(f'content="{build_site.SITE_URL}{name}"') == 2


def test_design_files_are_unchanged_and_carry_their_licenses():
    record = json.loads(
        (build_site.ROOT / "flame-carbon.json").read_text(encoding="utf-8")
    )
    assert record["sha256"].keys() == record["files"].keys()
    for name, checksum in record["sha256"].items():
        assert (
            hashlib.sha256((build_site.ROOT / name).read_bytes()).hexdigest()
            == checksum
        ), name
    notices = (build_site.ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^):]+)\)", notices)
    assert {"flame-carbon.json", "LICENSES/Apache-2.0.txt"} < set(links)
    assert all((build_site.ROOT / link).is_file() for link in links)
    assert "Version 2.0, January 2004" in (
        build_site.ROOT / "LICENSES" / "Apache-2.0.txt"
    ).read_text(encoding="utf-8")


def colours(png):
    """The colours of a print, without its empty cells."""
    width, height = struct.unpack(">II", png[16:24])
    chunks, at = {}, 8
    while at < len(png):
        size, kind = struct.unpack(">I4s", png[at : at + 8])
        chunks[kind] = png[at + 8 : at + 8 + size]
        at += size + 12
    rows, stride = zlib.decompress(chunks[b"IDAT"]), 1 - (-width // 4)
    used = {
        byte >> shift & 3
        for y in range(height)
        for byte in rows[y * stride + 1 : (y + 1) * stride]
        for shift in (0, 2, 4, 6)
    }
    return {chunks[b"PLTE"][3 * i : 3 * i + 3].hex() for i in used if i}


def test_prints_have_the_colours_of_their_ground():
    ink, white, flame, carbon = "12181b", "efebdd", "ff7839", "3d474d"
    prints = {
        png.stem: colours(png.read_bytes())
        for png in (build_site.PACKED / "prints").glob("*.png")
    }
    # On the sun a fish prints ink, and so does the stripe on the boat.
    assert prints["minnow-l-sun"] == prints["minnow-m-sun"] == {ink, flame}
    assert flame in prints["boat"] and flame not in prints["boat-sun"]
    # Behind the project signs the rocks are carbon. Alone they are white.
    assert prints["floor-far-dark"] == prints["floor-mid-dark"] == {ink, carbon}
    assert (
        prints["floor-far"]
        == prints["floor-mid"]
        == prints["floor-near"]
        == {ink, white}
    )
    assert carbon in prints["minnow-d"]
    # The snow is never white, and only the sparks at the floor have the Flame of living light.
    flecks = {
        name: prints.pop(name)
        for name in ("snow-far", "snow-mid", "snow-near", "sparks")
    }
    assert flecks == {
        "snow-far": {"525456", "8e9194"},
        "snow-mid": {"525456", "8e9194"},
        "snow-near": {"525456", "8e9194"},
        "sparks": {flame},
    }
    assert all(
        white in tones
        for name, tones in prints.items()
        if not name.endswith(("-sun", "-dark")) and name != "sun"
    )


def test_prints_fit_the_style_sheet():
    # The style sheet runs through each strip by whole pictures, so its numbers and the files must agree.
    folder = build_site.PACKED / "prints"
    size = {
        png.stem: struct.unpack(">II", png.read_bytes()[16:24])
        for png in folder.glob("*.png")
    }
    css = (build_site.PACKED / "site.css").read_text(encoding="utf-8")
    strips = re.findall(
        r"\.critter\.([\w-]+)\{--cols: (\d+);--rows: (\d+);--frames: (\d+);[^}]*?url\(prints/([\w-]+)\.png\)",
        css,
    )
    assert len(strips) == 15
    for kind, cols, rows, frames, name in strips:
        assert kind == name and size[name] == (int(cols) * int(frames), int(rows)), kind
    assert size["boat"] == size["boat-sun"] == (135, 34) and size["bubble"] == (
        6 * 8,
        8,
    )
    assert all(
        size[name] == size[name.removesuffix("-sun").removesuffix("-dark")]
        for name in size
    )
    assert {size[f"floor-{layer}"] for layer in ("far", "mid", "near")} == {(640, 100)}
    assert set(re.findall(r"url\(prints/([\w-]+)\.png\)", css)) == set(size)
    # Each layer of the snow falls by the height of its tile, so its loop has no seam.
    falls = re.findall(
        r"--fall: (\d+)px;--steps: (\d+);[^}]*?url\(prints/(snow-\w+)\.png\)", css
    )
    assert len(falls) == 3 and all(
        size[name][1] == int(fall) == int(steps) for fall, steps, name in falls
    )
    script = (build_site.PACKED / "site.js").read_text(encoding="utf-8")
    kinds = {
        kind
        for group in re.findall(r"kind:\[([^\]]+)\]", script)
        for kind in re.findall(r'"([\w-]+)"', group)
    }
    assert kinds == {kind for kind, *_ in strips}


def test_boat_flies_the_name_in_signal_flags():
    outputs = build_site.build_site_outputs()
    page = outputs["index.html"].decode()
    boat = re.findall(r'<div class="boat" aria-hidden="true">.*', page)
    assert len(boat) == 1
    flown = [
        re.findall(r'<path class="(\w)" d="([^"]+)"', flag)
        for flag in re.findall(r"<i style=[^>]+>(<svg.*?</svg>)", boat[0])
    ]
    code = {
        tuple(map(tuple, parts)): letter for letter, parts in build_site.FLAGS.items()
    }
    assert "".join(code[tuple(flag)] for flag in flown) == "SCUBADIVE"
    assert all(
        b'class="boat"' not in html
        for name, html in outputs.items()
        if name.endswith(".html") and name != "index.html"
    )


def test_last_screen_links_the_family_on_the_home_page_only():
    outputs = build_site.build_site_outputs()
    page = outputs["index.html"].decode()
    signs = re.search(
        r'<nav class="project-signs" aria-label="Scuba Labs projects">(.*?)</nav>', page
    )
    assert signs
    assert re.findall(
        r'<a href="([^"]+)"[^>]*><img src="assets/signs/[^"]+"[^>]*>([^<]+)</a>',
        signs[1],
    ) == [
        ("https://scubaos.pages.dev/", "Scuba OS"),
        ("https://scubamount.github.io/scubadive/", "Scubadive"),
        ("https://scubamount.github.io/agent-inflight/", "Agent Inflight"),
        ("https://github.com/scubamount/scuba-replay", "Scuba Replay"),
        ("https://github.com/scubamount/scuba-filter", "Scuba Filter"),
        ("https://github.com/scubamount/model-mesh", "Model Mesh"),
    ]
    assert re.findall(r'aria-current="page"><img [^>]*>([^<]+)<', signs[1]) == [
        "Scubadive"
    ]
    assert page.index('id="wiki"') < signs.start() < page.index("<footer")
    for name, html_doc in outputs.items():
        if name.endswith(".html") and name != "index.html":
            assert (
                b"project-signs" not in html_doc
                and b"ends.css" not in html_doc
                and b'class="sea-floor"' in html_doc
            ), name
            assert b"sc-mark" not in html_doc and b"scene.css" not in html_doc, name


def test_a_marker_lies_on_a_few_words():
    page = build_site.build_site_outputs()["index.html"].decode()
    marks = re.findall(r'<mark class="sc-mark">([^<]+)</mark>', page)
    assert len(marks) == page.count("<mark") == 12
    assert all(2 <= len(words.split()) <= 5 for words in marks), marks
    # One in a paragraph, and one in each stage of the loop.
    assert all(part.count("<mark") <= 1 for part in re.split(r"</p>|</li>", page))


def test_the_menu_leads_to_the_parts_of_the_first_page():
    outputs = build_site.build_site_outputs()
    page = outputs["index.html"].decode()
    for name, html_doc in outputs.items():
        if name.endswith(".html"):
            menu = re.search(
                r'<nav class="primary-nav".*?</nav>', html_doc.decode(), re.S
            )[0]
            first = (
                ""
                if name == "index.html"
                else "../index.html"
                if "/" in name
                else "index.html"
            )
            targets = re.findall(r'href="([^"]*)#([^"]+)"', menu)
            assert [part for _, part in targets] == [
                "run",
                "language",
                "inside",
                "evidence",
                "wiki",
            ], name
            assert all(
                address == first and f'id="{part}"' in page for address, part in targets
            ), name


def test_wiki_links_to_the_home_page_reach_a_section():
    outputs = build_site.build_site_outputs()
    home = outputs["index.html"].decode()
    for name, doc in outputs.items():
        if name.startswith("wiki/") and name.endswith(".html"):
            for section in re.findall(r'href="\.\./index\.html#([^"]+)"', doc.decode()):
                assert f'id="{section}"' in home, (name, section)


def test_every_page_waits_for_its_style_sheets():
    # A script after them holds the page until they are there. Without one, Safari can run site.js first,
    # and then it measures a page without its styles.
    for name, html_doc in build_site.build_site_outputs().items():
        if name.endswith(".html"):
            head = html_doc.split(b"</head>")[0]
            assert head.index(b"<script>") > head.rindex(b'rel="stylesheet"'), name


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_sun_and_light_in_browser(width, height):
    playwright = pytest.importorskip("playwright.sync_api")
    base = "http://127.0.0.1/scubadive/"
    with playwright.sync_playwright() as p:
        chrome = os.environ.get("SCUBADIVE_TEST_BROWSER", p.chromium.executable_path)
        if not Path(chrome).is_file():
            pytest.skip("Install Playwright Chromium or set SCUBADIVE_TEST_BROWSER")
        browser = p.chromium.launch(executable_path=chrome, headless=True)

        def visit(script=None, **options):
            context = browser.new_context(
                viewport={"width": width, "height": height}, **options
            )
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route(
                "**/*",
                lambda route: (
                    route.fulfill(
                        path=build_site.DIST / route.request.url.removeprefix(base)
                    )
                    if route.request.url.startswith(base)
                    else route.abort()
                ),
            )
            if script:
                page.add_init_script(script)
            page.goto(base + "index.html")
            return page, errors

        # Every WebGL context of the page, so that a test can lose them.
        contexts = """window.contexts = []; HTMLCanvasElement.prototype.getContext = (get => function (kind, ...rest) {
            const context = get.call(this, kind, ...rest);
            if (kind === 'webgl2' && context && !contexts.includes(context)) contexts.push(context);
            return context;
        })(HTMLCanvasElement.prototype.getContext);"""
        page, errors = visit(contexts)
        page.wait_for_selector(".has-print.has-sun .sun-fall")
        page.wait_for_timeout(500)
        # The rows of the page that the lines of the sun cover, and the small text and controls below them.
        rows = """() => {
            const el = document.querySelector('.sun-fall'), box = el.getBoundingClientRect();
            const cells = el.getContext('2d').getImageData(0, 0, el.width, el.height).data, on = [];
            for (let i = 3; i < cells.length; i += 4) if (cells[i]) on.push(Math.floor(i / 4 / el.width));
            const at = row => box.top + scrollY + row * box.height / el.height;
            return on.length ? [at(on[0]), at(on.at(-1) + 1)] : null;
        }"""
        top = "el => el.getBoundingClientRect().top + scrollY"
        first, second = (
            page.locator(".hero h1").evaluate(top),
            page.locator(".hero h1 .mark").evaluate(top),
        )
        text = page.locator(".hero-copy p:not(.depth-tag)").first.evaluate(top)
        _, low = page.evaluate(rows)
        assert first < low < text and low < second + 40
        # The pointer goes through every picture, and none of them is announced.
        assert page.evaluate("""() => {
            const r = document.querySelector('.sun-fall').getBoundingClientRect();
            return document.elementFromPoint(r.left + r.width / 2, r.top + 20).closest('canvas, .boat') === null &&
                [...document.querySelectorAll('canvas, .sun, .boat, .sealife, .sea-floor')].every(el => el.closest('[aria-hidden="true"]'));
        }""")
        # The fish in front of the sun are the same school in ink, at the same place.
        assert page.evaluate("""() => {
            const at = layer => [...document.querySelectorAll(`.hero > .sealife${layer} .swimmer:first-child .critter`)].map(el => {
                const r = el.getBoundingClientRect();
                return `${Math.round(r.left)} ${Math.round(r.top)}`;
            });
            const ink = at('.on-sun'), white = at(':not(.on-sun)');
            return ink.length === 12 && ink.join() === white.join() && document.querySelector('.sealife.on-sun > div').style.clipPath.startsWith('polygon');
        }""")
        # The line of flags runs from the bow of the boat to its stern, also in front of the sun.
        assert page.evaluate("""() => {
            const [boat, rig] = ['.boat', '.rig'].map(name => document.querySelector(name).getBoundingClientRect());
            return Math.abs((rig.left - boat.left) / boat.width - 5.5 / 135) < .01 && Math.abs(rig.width / boat.width - 126 / 135) < .01;
        }""")
        # On a wide screen one Flame line of the light goes down between the words and the bench. On a phone the depth bar is that line.
        line = page.evaluate("""() => {
            const el = document.querySelector('.hero .rays canvas'), cells = el.getContext('2d').getImageData(0, 0, el.width, el.height).data, on = new Set();
            for (let i = 0; i < cells.length; i += 4) if (cells[i + 3] && cells[i] > 200 && cells[i + 2] < 100) on.add((i / 4) % el.width);
            const box = el.getBoundingClientRect();
            return [...on].sort((a, b) => a - b).map(x => box.left + x * box.width / el.width);
        }""")
        if width < 700:
            assert line == []
        else:
            words = page.locator(".hero h1").evaluate(
                "el => { const r = document.createRange(); r.selectNodeContents(el); return Math.max(...[...r.getClientRects()].map(q => q.right)); }"
            )
            assert (
                len(line) == 2
                and words + 12 < line[0]
                and line[1] + 12
                < page.locator("#bench").evaluate(
                    "el => el.getBoundingClientRect().left"
                )
            )
        # The light moves, and Pause motion stops it.
        light = "() => document.querySelector('.hero .rays canvas').toDataURL()"
        before = page.evaluate(light)
        page.wait_for_function(
            "before => document.querySelector('.hero .rays canvas').toDataURL() !== before",
            arg=before,
            timeout=4000,
        )
        page.locator("#motion-toggle").click()
        page.wait_for_timeout(300)
        before = page.evaluate(light)
        page.wait_for_timeout(600)
        assert page.evaluate(light) == before
        # The scroll pulls the lines over the text, also while the water rests. The hand stays on the wheel here.
        page.evaluate("""() => {
            let step = 1;
            window.scrollTo({top: innerHeight * .24, behavior: 'instant'});
            window.hand = setInterval(() => window.scrollBy({top: step = -step, behavior: 'instant'}), 100);
        }""")
        page.wait_for_timeout(1200)
        pulled = page.evaluate(rows)
        assert pulled[1] > text
        # A lost graphics context leaves the last print, also when the page moves.
        page.evaluate(
            "window.lost = contexts.map(c => c.getExtension('WEBGL_lose_context')); lost.forEach(c => c.loseContext())"
        )
        page.evaluate("window.scrollBy({top: 3, behavior: 'instant'})")
        page.wait_for_timeout(400)
        assert page.evaluate(rows)[1] > text
        page.evaluate("lost.forEach(c => c.restoreContext())")
        page.wait_for_timeout(900)
        assert page.evaluate(rows)[1] > text
        # When the scroll rests there, the rest runs down by itself, and the words are clean. At the top the sun is back.
        page.evaluate("clearInterval(hand)")
        place = page.evaluate("scrollY")
        page.wait_for_function(f"({rows})() === null", timeout=8000)
        assert page.evaluate("scrollY") == place
        page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
        page.wait_for_function(
            f"(low => {{ const on = ({rows})(); return on && Math.abs(on[1] - low) < 5; }})({low})",
            timeout=8000,
        )
        # The first screen stands still until the sun is gone.
        page.evaluate("""() => {
            const stand = parseFloat(getComputedStyle(document.body).getPropertyValue('--stand')) / 100;
            window.scrollTo({top: innerHeight * stand, behavior: 'instant'});
        }""")
        page.wait_for_function(f"({rows})() === null", timeout=8000)
        assert (
            abs(
                page.locator(".site-header").evaluate(
                    "el => el.getBoundingClientRect().top"
                )
            )
            < 1
        )
        assert not page.locator("#inside .rays, #evidence .rays, #wiki .rays").count()
        # Past the first screen the sun comes to rest. Then it draws nothing, and a new size of the window waits.
        page.evaluate("""() => {
            const c = document.querySelector('.sun-fall').getContext('2d'), draw = c.drawImage;
            window.draws = window.still = 0;
            c.drawImage = (...given) => { window.draws += 1; window.still = 0; draw.apply(c, given); };
            (function frame() { window.still += 1; requestAnimationFrame(frame); })();
            window.scrollTo({top: 3800, behavior: 'instant'});
        }""")
        page.wait_for_function("window.still > 20", timeout=15000)
        page.evaluate("window.draws = 0")
        for y in (4000, 4200, 4400):
            page.evaluate("y => window.scrollTo({top: y, behavior: 'instant'})", y)
            page.wait_for_timeout(120)
        page.evaluate("window.dispatchEvent(new Event('resize'))")
        page.wait_for_timeout(400)
        assert page.evaluate("draws") == 0
        assert not errors
        page.context.close()

        # Less motion: a still print, and the scroll leaves it alone. So is the last screen.
        page, errors = visit(reduced_motion="reduce")
        page.wait_for_selector(".has-print.has-sun .sun-fall")
        page.wait_for_timeout(500)
        before = page.evaluate(rows)
        page.evaluate("window.scrollTo(0, innerHeight * .3)")
        page.wait_for_timeout(400)
        assert page.evaluate(rows) == before
        signs = page.locator(".project-signs img")
        assert signs.count() == 6
        positions = []
        for share in (0.6, 0.3, 0):
            page.evaluate(
                "share => window.scrollTo(0, document.documentElement.scrollHeight - innerHeight * (1 + share))",
                share,
            )
            page.wait_for_timeout(400)
            positions.append(
                signs.evaluate_all("""images => images.map(img => {
                    const r = img.getBoundingClientRect();
                    return [r.left, Math.round(r.top + scrollY), r.width, r.height, img.naturalWidth];
                })""")
            )
        assert all(min(box[2:]) > 0 for box in positions[0])
        assert all(frame == positions[0] for frame in positions)
        assert not errors
        page.context.close()

        # The setting can change while the page is open: nothing loops then, and the light moves again after it.
        page, errors = visit()
        page.wait_for_selector(".has-print.has-sun .sun-fall")
        page.wait_for_timeout(300)
        page.emulate_media(reduced_motion="reduce")
        page.wait_for_function(
            """() => document.getAnimations().every(a =>
            a.playState !== 'running' || a.effect.getTiming().iterations !== Infinity)""",
            timeout=2000,
        )
        page.emulate_media(reduced_motion="no-preference")
        page.wait_for_timeout(300)
        before = page.evaluate(light)
        page.wait_for_function(
            "before => document.querySelector('.hero .rays canvas').toDataURL() !== before",
            arg=before,
            timeout=4000,
        )
        assert not errors
        page.context.close()

        # Without WebGL the light is drawn, and the sun and signs are still prints.
        page, errors = (
            visit("""HTMLCanvasElement.prototype.getContext = (get => function (kind, ...rest) {
            return kind === 'webgl2' ? null : get.call(this, kind, ...rest);
        })(HTMLCanvasElement.prototype.getContext);""")
        )
        page.wait_for_selector(".sun-still")
        assert page.locator("[data-depth]").evaluate_all("""zones => zones.every(zone => {
            const lit = Number(zone.dataset.depth) < 25;
            return zone.querySelectorAll(':scope > .rays > i').length === (lit ? 3 : 0)
                && zone.querySelectorAll(':scope > .guide-light').length === (lit ? 1 : 0);
        })""")
        assert not page.locator(".has-print, .has-sun").count() and not errors
        # The still sun lies over the light, the grounds of the words and the white fish.
        assert page.evaluate("""() => {
            const sun = document.querySelector('.sun-still'), below = [...document.querySelectorAll('.hero > :is(.rays, .grounds, .sealife:not(.on-sun))')];
            return below.length === 3 && below.every(el => el.compareDocumentPosition(sun) & Node.DOCUMENT_POSITION_FOLLOWING);
        }""")
        page.context.close()

        # Without scripts the page is complete.
        page, _ = visit(java_script_enabled=False)
        assert (
            page.locator(".project-signs a").count() == 6
            and page.locator(".run-step").count() == 3
        )
        assert page.locator(".project-signs a").last.bounding_box()["height"] > 200
        browser.close()


@pytest.mark.parametrize("width,height", [(1280, 800), (390, 844), (320, 640)])
def test_replay_in_browser(width, height):
    playwright = pytest.importorskip("playwright.sync_api")
    base = "http://127.0.0.1/scubadive/"
    with playwright.sync_playwright() as p:
        chrome = os.environ.get("SCUBADIVE_TEST_BROWSER", p.chromium.executable_path)
        if not Path(chrome).is_file():
            pytest.skip("Install Playwright Chromium or set SCUBADIVE_TEST_BROWSER")
        browser = p.chromium.launch(executable_path=chrome, headless=True)
        page = browser.new_page(
            viewport={"width": width, "height": height},
            reduced_motion="reduce",
            color_scheme="light",
        )
        errors = []
        page.on("pageerror", errors.append)
        page.route(
            "**/*",
            lambda route: (
                route.fulfill(
                    path=build_site.DIST / route.request.url.removeprefix(base)
                )
                if route.request.url.startswith(base)
                else route.abort()
            ),
        )
        page.goto(base + "index.html")
        page.locator('.hero-actions a[href="#run"]').click()
        assert page.url.endswith("#run")
        assert page.locator("#run-title").evaluate(
            "el => el.getBoundingClientRect().top < innerHeight"
        )
        page.locator(".hero-actions a").first.click()
        assert page.url.endswith("#walkthrough")
        assert page.locator("#walkthrough").evaluate(
            "el => Math.abs(el.getBoundingClientRect().top) < 2"
        )
        story = page.get_by_role("region", name="Export a report as a PDF")
        assert story.get_by_role("heading", level=2).all_text_contents() == [
            "Export a report as a PDF"
        ]
        assert story.get_by_role("heading", level=3).count() == 4
        stage = page.locator("#walkthrough .viewport")
        assert stage.evaluate("el => el.getBoundingClientRect().bottom <= innerHeight")
        for i, view in enumerate(("export", "pdf", "name", "documents")):
            page.locator(".story-beat").nth(i).evaluate(
                "el => el.scrollIntoView({block:'end'})"
            )
            page.wait_for_function(
                "view => document.querySelector('#walkthrough .viewport').dataset.view === view",
                arg=view,
                timeout=1500,
            )
        assert stage.locator(".file-row").is_visible()
        assert stage.evaluate("el => getComputedStyle(el).transform === 'none'")
        page.locator("#bench").evaluate("el => el.scrollIntoView({block:'center'})")
        step = page.locator("#bench-step")
        assert step.evaluate(
            "el => el.getBoundingClientRect().top >= 0 && "
            "el.getBoundingClientRect().bottom <= innerHeight"
        )
        play = page.locator("#bench-play")
        assert page.locator("#bench-counter").inner_text() == "Step 1 of 6"
        assert play.inner_text() == "Play"
        assert (
            page.locator("html").evaluate("el => getComputedStyle(el).scrollBehavior")
            == "auto"
        )
        play.click()
        assert play.inner_text() == "Pause"
        assert play.evaluate("el => document.activeElement === el")
        page.keyboard.press("Enter")
        assert play.inner_text() == "Play"
        controls_y = step.evaluate("el => el.offsetTop")
        for selector in (
            ".export-option",
            ".pdf-option",
            ".filename",
            ".saved-note",
            ".file-row",
        ):
            step.click()
            assert page.locator("#bench").locator(selector).is_visible()
            assert step.evaluate("el => el.offsetTop") == controls_y
        assert "Verified: Reef survey.pdf" in page.locator("#bench-result").inner_text()
        assert page.locator("#bench .file-row").is_visible()
        page.locator("#bench-reset").click()
        assert page.locator("#bench-counter").inner_text() == "Step 0 of 6"
        assert page.locator("#bench .file-row").is_hidden()
        page.locator("#tab-automation").press("ArrowRight")
        page.locator("#bench-tape button").last.click()
        assert page.locator("#bench .chart-hint").is_visible()
        page.locator("#tab-guide").press("ArrowRight")
        page.locator("#bench-tape button").last.click()
        assert page.locator("#bench .empty-folder").is_visible()
        assert "Passed" in page.locator("#bench-result").inner_text()
        play.click()
        page.locator("#tab-testing").press("Home")
        assert play.inner_text() == "Play"
        assert page.locator("#bench .empty-folder").is_hidden()
        page.emulate_media(reduced_motion="no-preference")
        page.clock.install()
        play.click()
        page.clock.run_for(4900)
        assert page.locator("#bench .formats").is_visible()
        page.locator("#tab-guide").click()
        page.clock.run_for(3000)
        assert page.locator("#bench .tool-focus").is_visible()
        assert page.locator("#bench .save-dialog").is_hidden()
        page.locator("#tab-automation").click()
        play.click()
        page.clock.run_for(13000)
        assert (
            play.inner_text() == "Pause"
            and page.locator("#bench .file-row").is_visible()
        )
        page.locator("#motion-toggle").click()
        assert (
            page.locator("#motion-toggle").inner_text() == "Play motion"
            and play.inner_text() == "Play"
        )
        page.emulate_media(reduced_motion="reduce")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("button:visible, a:visible").evaluate_all(
            "els => els.every(el => el.offsetHeight >= 44 && el.offsetWidth >= 44)"
        )
        # The list of files is all there without a scroll to the side.
        assert page.locator(".table-scroll").evaluate(
            "el => el.scrollWidth <= el.clientWidth"
        )
        if width < 600:
            rows = page.locator(".loop-figure li").all()
            assert len(rows) == 4
            first, second = rows[0].bounding_box(), rows[1].bounding_box()
            assert first and second and second["y"] > first["y"]
        page.locator('a[href="wiki/overview.html"]').first.click()
        page.wait_for_url(base + "wiki/overview.html", wait_until="domcontentloaded")
        assert page.locator("html").get_attribute("data-motion") == "paused"
        page.locator('.primary-nav a[href="../index.html#run"]').click()
        page.wait_for_url(base + "index.html#run", wait_until="domcontentloaded")
        assert page.url == base + "index.html#run"
        page.goto(base + "findings.html")
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors
        browser.close()


def test_page_comes_to_rest_softly_at_both_ends():
    playwright = pytest.importorskip("playwright.sync_api")
    base = "http://127.0.0.1/scubadive/"
    # How far the first or the last block is from its place at rest, with this much scroll left.
    # The first screen stands still for a while, and the page starts after that.
    left = """async ([end, scroll]) => {
        const all = document.documentElement.scrollHeight - innerHeight;
        const stand = innerHeight * parseFloat(getComputedStyle(document.body).getPropertyValue("--stand") || 0) / 100;
        scrollTo({top: end ? all - scroll : stand + scroll, behavior: "instant"});
        await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
        return end ? document.querySelector("footer").getBoundingClientRect().bottom - innerHeight
                   : -document.querySelector(".site-header").getBoundingClientRect().top;
    }"""
    with playwright.sync_playwright() as p:
        chrome = os.environ.get("SCUBADIVE_TEST_BROWSER", p.chromium.executable_path)
        if not Path(chrome).is_file():
            pytest.skip("Install Playwright Chromium or set SCUBADIVE_TEST_BROWSER")
        browser = p.chromium.launch(executable_path=chrome, headless=True)
        page = browser.new_page(
            viewport={"width": 1280, "height": 800}, reduced_motion="no-preference"
        )
        page.route(
            "**/*",
            lambda route: (
                route.fulfill(
                    path=build_site.DIST / route.request.url.removeprefix(base)
                )
                if route.request.url.startswith(base)
                else route.abort()
            ),
        )
        page.goto(base + "index.html")
        page.evaluate("document.fonts.ready.then(() => true)")
        for end in (False, True):
            page.evaluate(left, [end, 0])
            page.wait_for_timeout(400)
            assert abs(page.evaluate(left, [end, 0])) < 1
            near, far, before, more = (
                page.evaluate(left, [end, px]) for px in (120, 240, 600, 700)
            )
            assert 15 < near < 60 and far < 150
            assert abs(more - before - 100) < 1
        assert abs(page.evaluate(left, [False, -500])) < 1
        # Each animation of the first screen moves a property of its own. Two on the same one shake while the page scrolls.
        moved = page.locator(
            ".hero"
        ).evaluate("""el => el.getAnimations().filter(a => a.timeline instanceof ScrollTimeline)
            .map(a => ["translate", "transform"].filter(name => a.effect.getKeyframes().some(frame => name in frame)))""")
        assert sorted(moved) == [["transform"], ["translate"]]
        # The walkthrough is held back at the start of the page. Its link arrives all the same.
        for start in (0, 160, 900, 1100):
            page.evaluate("y => scrollTo({top: y, behavior: 'instant'})", start)
            page.locator(".hero-actions a").first.click()
            page.wait_for_function(
                "Math.abs(document.querySelector('#walkthrough').getBoundingClientRect().top) < 2"
            )
            assert page.evaluate("document.activeElement.id") == "walkthrough"
        page.emulate_media(reduced_motion="reduce")
        assert page.evaluate("getComputedStyle(document.body).paddingBlock") == "0px"
        # The page has another length now, and for a moment it takes the reader back to the same place.
        page.wait_for_timeout(400)
        assert abs(page.evaluate(left, [False, 120]) - 120) < 1
        browser.close()


@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_scenes_hold_and_rest_on_their_result(width, height):
    playwright = pytest.importorskip("playwright.sync_api")
    base = "http://127.0.0.1/scubadive/"
    with playwright.sync_playwright() as p:
        chrome = os.environ.get("SCUBADIVE_TEST_BROWSER", p.chromium.executable_path)
        if not Path(chrome).is_file():
            pytest.skip("Install Playwright Chromium or set SCUBADIVE_TEST_BROWSER")
        browser = p.chromium.launch(executable_path=chrome, headless=True)
        page = browser.new_page(
            viewport={"width": width, "height": height}, reduced_motion="no-preference"
        )
        errors = []
        page.on("pageerror", errors.append)
        page.route(
            "**/*",
            lambda route: (
                route.fulfill(
                    path=build_site.DIST / route.request.url.removeprefix(base)
                )
                if route.request.url.startswith(base)
                else route.abort()
            ),
        )
        page.goto(base + "index.html")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.wait_for_selector(".run-edge .sc-glow", state="attached")

        def go(y):
            page.evaluate("y => window.scrollTo({top: y, behavior: 'instant'})", y)

        def top(selector):
            return page.locator(selector).evaluate(
                "el => el.getBoundingClientRect().top"
            )

        # Somebody flings through the page. The walkthrough shows all its steps, in order.
        page.evaluate("""() => {
            const beats = [...document.querySelectorAll('.story-beat')];
            window.seen = [];
            new MutationObserver(list => list.forEach(({ target }) => {
                if (target.hasAttribute('data-active')) window.seen.push(beats.indexOf(target));
            })).observe(document.querySelector('.story-copy'), { subtree: true, attributeFilter: ['data-active'] });
        }""")
        go(3 * height)
        # At the start of the page the walkthrough is held back, and the next frame lets it go.
        page.wait_for_timeout(200)
        start = 3 * height + top("#walkthrough")
        go(start - 700)
        page.wait_for_timeout(300)
        page.evaluate("window.seen.length = 0")
        for y in (0, 700, 1400, 2.4 * height):
            go(start + y)
            page.wait_for_timeout(60)
        page.wait_for_function("window.seen.includes(3)", timeout=8000)
        assert page.evaluate("window.seen") == [1, 2, 3]
        # It stands there with its result until the next part comes up over it.
        end = (
            start
            + page.locator(".story-grid").evaluate("el => el.offsetHeight")
            - 2 * height
        )
        for y in (start + 2.5 * height, end):
            go(y)
            page.wait_for_timeout(100)
            assert abs(top(".story-copy")) < 1
            assert (
                page.locator("#walkthrough .viewport").get_attribute("data-view")
                == "documents"
            )
        assert abs(top("#run") - height) < 2
        go(end + height)
        assert abs(top("#run")) < 2

        # The other scenes stand still too, and are over long before they end.
        done = {
            "language": "document.querySelector('.grammar-tabs button:last-child').getAttribute('aria-selected') === 'true'",
            "inside": "document.querySelectorAll('.loop-figure .is-lit').length === 4",
            "evidence": "[...document.querySelectorAll('.figure .value')].every(el => el.textContent === el.dataset.final)",
            "wiki": "document.querySelectorAll('.wiki-group.is-on').length === 3",
        }
        held = page.locator(".holds").evaluate_all(
            "els => els.map(el => el.closest('section').id)"
        )
        assert held == (["inside", "evidence"] if width < 700 else list(done))
        for zone in held:
            scene, stage = f"#{zone} .holds", f"#{zone} .holds > .hold-stage"
            page.locator(scene).evaluate(
                "el => el.scrollIntoView({behavior: 'instant'})"
            )
            begin = page.evaluate("scrollY") - page.locator(stage).evaluate(
                "el => parseFloat(getComputedStyle(el).top)"
            )
            way = page.locator(scene).evaluate(
                "el => el.offsetHeight - el.firstElementChild.offsetHeight"
            )
            places = []
            for share in (0.05, 0.7, 0.95):
                go(begin + share * way)
                page.wait_for_timeout(100)
                places.append(top(stage))
                if share > 0.05:
                    page.wait_for_function(done[zone], timeout=8000)
            assert max(places) - min(places) < 1
            if zone == "evidence":
                # A number never stops half way. When the scroll rests, the scene counts to the end.
                go(begin + 0.95 * way - 1.5 * height)
                page.wait_for_timeout(200)
                go(begin + 0.2 * way)
                page.wait_for_function(done[zone], timeout=8000)

        # The scenes of the deep fit in a lower window too.
        page.set_viewport_size({"width": width, "height": 600})
        page.wait_for_function(
            "!document.querySelector('.stands') && document.querySelector('#inside .holds')",
            timeout=4000,
        )
        # In a low window, with less motion and on paper nothing stands still, and every scene shows its end.
        page.set_viewport_size({"width": width, "height": 560})
        page.wait_for_function(
            "!document.querySelector('.stands, .holds')", timeout=4000
        )
        assert page.evaluate(done["evidence"])
        assert page.locator(".sc-mark").evaluate_all(
            "els => els.every(el => getComputedStyle(el).getPropertyValue('--sc-ink') === '100%')"
        )
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_function(
            "document.querySelector('.stands') && document.querySelector('.holds')",
            timeout=4000,
        )
        page.emulate_media(media="print")
        assert page.evaluate(
            "[...document.querySelectorAll('.story-beat > div, .reveal')].every(el => getComputedStyle(el).opacity === '1')"
        )
        assert page.evaluate(
            "document.querySelector('#run').getBoundingClientRect().top >= document.querySelector('.story-copy').getBoundingClientRect().bottom"
        )
        page.emulate_media(media="screen", reduced_motion="reduce")
        page.wait_for_function(
            "!document.querySelector('.stands, .holds')", timeout=4000
        )
        page.wait_for_timeout(500)
        # Nothing covers the walkthrough there, so the glow begins below the last line of the editor.
        for share in (0.5, 0.2, 0):
            go(page.evaluate("scrollY") + top("#run") - share * height)
            page.wait_for_timeout(200)
            line = page.locator(".story-stage a").evaluate(
                "el => el.getBoundingClientRect().bottom"
            )
            assert line + 8 < top(".run-edge .sc-glow"), share
        assert not errors
        browser.close()


@pytest.mark.parametrize("width,height", [(1512, 790), (1280, 720), (1024, 768)])
def test_a_scene_keeps_its_heading_in_the_window(width, height):
    playwright = pytest.importorskip("playwright.sync_api")
    base = "http://127.0.0.1/scubadive/"
    with playwright.sync_playwright() as p:
        chrome = os.environ.get("SCUBADIVE_TEST_BROWSER", p.chromium.executable_path)
        if not Path(chrome).is_file():
            pytest.skip("Install Playwright Chromium or set SCUBADIVE_TEST_BROWSER")
        browser = p.chromium.launch(executable_path=chrome, headless=True)
        page = browser.new_page(
            viewport={"width": width, "height": height}, reduced_motion="no-preference"
        )
        page.route(
            "**/*",
            lambda route: (
                route.fulfill(
                    path=build_site.DIST / route.request.url.removeprefix(base)
                )
                if route.request.url.startswith(base)
                else route.abort()
            ),
        )
        page.goto(base + "index.html")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.wait_for_selector(".run-edge .sc-glow", state="attached")
        # In the middle of each scene, is its heading whole in the window, and all of the scene with it?
        for zone in ("language", "inside", "evidence", "wiki"):
            seen = page.evaluate(
                """async zone => {
                const track = document.querySelector(`#${zone} .holds`), stage = track.firstElementChild;
                track.scrollIntoView({ behavior: 'instant' });
                window.scrollBy({ top: (track.offsetHeight - stage.offsetHeight) / 2, behavior: 'instant' });
                await new Promise(done => setTimeout(done, 300));
                const of = el => el.getBoundingClientRect(), whole = box => box.top >= 0 && box.bottom <= innerHeight;
                return [whole(of(document.querySelector(`#${zone} h2`))), whole(of(stage))];
            }""",
                zone,
            )
            assert seen == [True, True], zone
        browser.close()


@pytest.mark.parametrize(
    "width,height", [(1440, 900), (1280, 720), (390, 844), (375, 667)]
)
def test_a_fast_scroll_still_sees_every_result(width, height):
    playwright = pytest.importorskip("playwright.sync_api")
    base = "http://127.0.0.1/scubadive/"
    with playwright.sync_playwright() as p:
        chrome = os.environ.get("SCUBADIVE_TEST_BROWSER", p.chromium.executable_path)
        if not Path(chrome).is_file():
            pytest.skip("Install Playwright Chromium or set SCUBADIVE_TEST_BROWSER")
        browser = p.chromium.launch(executable_path=chrome, headless=True)
        page = browser.new_page(
            viewport={"width": width, "height": height}, reduced_motion="no-preference"
        )
        page.route(
            "**/*",
            lambda route: (
                route.fulfill(
                    path=build_site.DIST / route.request.url.removeprefix(base)
                )
                if route.request.url.startswith(base)
                else route.abort()
            ),
        )
        page.goto(base + "index.html")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.wait_for_selector(".run-edge .sc-glow", state="attached")
        # Somebody goes through the whole page with 2000 px in a second and never stops. For how long does the
        # end of each scene stand there, whole in the window?
        seen = page.evaluate("""() => new Promise(done => {
            const one = name => document.querySelector(name), all = name => [...document.querySelectorAll(name)];
            const over = {
                walkthrough: ['.story-stage .viewport', () => one('#walkthrough .viewport').dataset.view === 'documents'],
                language: ['.lang-grid', () => one('.grammar-tabs button:last-child').getAttribute('aria-selected') === 'true'],
                inside: ['.loop-figure', () => all('.loop-figure .is-lit').length === 4],
                evidence: ['.evidence-figures', () => all('.figure .value').every(el => el.textContent === el.dataset.final)],
                wiki: ['.wiki-grid', () => all('.wiki-group.is-on').length === 3],
            }, seen = {};
            let y = 0, last = performance.now();
            requestAnimationFrame(function frame(now) {
                /* A slow computer paints a few frames in a second. The hand waits for them. */
                const ms = Math.min(50, now - last), run = one('#run').getBoundingClientRect().top;
                last = now;
                for (const [zone, [part, ends]] of Object.entries(over)) {
                    if (!one(`#${zone}`).matches(':has(.holds), .stands')) continue;
                    const box = one(part).getBoundingClientRect();
                    const whole = box.top > -2 && box.bottom < (run > 0 ? Math.min(run, innerHeight) : innerHeight) + 2;
                    seen[zone] = (seen[zone] || 0) + (whole && ends() ? ms : 0);
                }
                window.scrollTo({ top: y += ms * 2, behavior: 'instant' });
                if (y < document.documentElement.scrollHeight) requestAnimationFrame(frame); else done(seen);
            });
        })""")
        assert list(seen) == (
            ["walkthrough", "inside", "evidence"]
            if width < 700
            else ["walkthrough", "language", "inside", "evidence", "wiki"]
        )
        assert min(seen.values()) > 100, seen
        browser.close()


def test_the_keyboard_and_the_links_find_their_place():
    playwright = pytest.importorskip("playwright.sync_api")
    base = "http://127.0.0.1/scubadive/"
    with playwright.sync_playwright() as p:
        chrome = os.environ.get("SCUBADIVE_TEST_BROWSER", p.chromium.executable_path)
        if not Path(chrome).is_file():
            pytest.skip("Install Playwright Chromium or set SCUBADIVE_TEST_BROWSER")
        browser = p.chromium.launch(executable_path=chrome, headless=True)
        page = browser.new_page(
            viewport={"width": 1440, "height": 900}, reduced_motion="no-preference"
        )
        page.route(
            "**/*",
            lambda route: (
                route.fulfill(
                    path=build_site.DIST / route.request.url.removeprefix(base)
                )
                if route.request.url.startswith(base)
                else route.abort()
            ),
        )
        page.goto(base + "index.html")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.wait_for_selector(".run-edge .sc-glow", state="attached")
        # All of the first screen is in the window, so the keyboard goes through it and moves no page.
        page.locator(".hero-actions a").first.focus()
        reached = []
        for _ in range(14):
            page.keyboard.press("Tab")
            page.wait_for_timeout(80)
            if not page.evaluate("document.activeElement.matches('.hero *')"):
                break
            reached.append(page.evaluate("scrollY"))
        assert len(reached) >= 9 and set(reached) == {0}
        # A link of First dive leads to its step, with some room above it, and the list lights that step.
        page.locator("#run").evaluate("el => el.scrollIntoView({behavior: 'instant'})")
        for i, step in enumerate(("checkout", "execute", "compare")):
            page.locator(f'.run-index a[href="#{step}"]').click()
            page.wait_for_function(
                f"Math.abs(document.querySelector('#{step}').getBoundingClientRect().top - 96) < 2",
                timeout=8000,
            )
            page.wait_for_function(
                f"document.querySelectorAll('.run-index li')[{i}].matches('.is-current')",
                timeout=2000,
            )
        browser.close()


def test_a_link_and_a_turned_phone_find_their_place_in_a_scene():
    playwright = pytest.importorskip("playwright.sync_api")
    base = "http://127.0.0.1/scubadive/"
    with playwright.sync_playwright() as p:
        chrome = os.environ.get("SCUBADIVE_TEST_BROWSER", p.chromium.executable_path)
        if not Path(chrome).is_file():
            pytest.skip("Install Playwright Chromium or set SCUBADIVE_TEST_BROWSER")
        browser = p.chromium.launch(executable_path=chrome, headless=True)
        tall, wide = {"width": 390, "height": 844}, {"width": 844, "height": 390}
        page = browser.new_page(viewport=tall, reduced_motion="no-preference")
        errors = []
        page.on("pageerror", errors.append)
        page.route(
            "**/*",
            lambda route: (
                route.fulfill(
                    path=build_site.DIST / route.request.url.removeprefix(base)
                )
                if route.request.url.startswith(base)
                else route.abort()
            ),
        )
        page.goto(base + "index.html")
        page.evaluate("document.fonts.ready.then(() => true)")
        page.wait_for_selector(".run-edge .sc-glow", state="attached")

        # The link leads to the first moment of the scene. There the marker runs by itself.
        page.locator(".hero-actions a").first.click()
        page.wait_for_function(
            "Math.abs(document.querySelector('#walkthrough').getBoundingClientRect().top) < 1"
        )
        page.wait_for_timeout(1500)
        first = page.locator(".story-beat .sc-mark").first
        assert (
            first.evaluate(
                "el => parseFloat(getComputedStyle(el).getPropertyValue('--sc-ink'))"
            )
            == 100
        )

        # The reader stays at the same place of the same part when the phone is turned, and when it is turned back.
        def place(selector):
            return page.locator(selector).first.evaluate(
                "el => { const b = el.getBoundingClientRect(); return (72 - b.top) / b.height; }"
            )

        for selector in (".story-grid", "#inside .hold-track", "#wiki .hold-track"):
            page.locator(selector).evaluate("""el => {
                const b = el.getBoundingClientRect();
                window.scrollTo({top: scrollY + b.top + 0.4 * b.height - 72, behavior: 'instant'});
            }""")
            page.wait_for_timeout(400)
            assert abs(place(selector) - 0.4) < 0.01
            for size in (wide, tall):
                page.set_viewport_size(size)
                page.wait_for_timeout(700)
                assert abs(place(selector) - 0.4) < 0.03, (selector, size)

        # High contrast takes gradients away. First dive still covers the walkthrough.
        page.emulate_media(forced_colors="active", reduced_motion="no-preference")
        assert (
            page.locator("#run")
            .evaluate("el => getComputedStyle(el).backgroundColor")
            .startswith("rgb(")
        )
        assert not errors
        browser.close()


def test_walkthrough_and_hyperframes_share_export_frames():
    from tools.export_walkthrough import composition

    page = build_site.build_site_outputs()["index.html"].decode()
    frames = re.findall(r'<article class="story-beat" data-view="(\w+)"', page)
    assert frames == ["export", "pdf", "name", "documents"]
    assert 'href="#walkthrough"' in page
    assert len(set(re.findall(' id="([^"]+)"', page))) == len(
        re.findall(' id="([^"]+)"', page)
    )
    film = composition()
    assert 'data-composition-id="scubadive"' in film
    assert re.findall(r'class="viewport" data-view="(\w+)"', film) == frames
    assert re.findall(r'class="clip" data-start="(\d+)"', film) == ["0", "3", "6", "9"]
    assert 'data-duration="12"' in film
    assert "data:font/woff2;base64," in film and "data:image/png;base64," in film
    assert 'src="https:' not in film and 'url("prints/' not in film
    # Each shot is deeper than the one before.
    assert re.findall(r'<div class="water"><\w+ class="(?:critter )?(\w+)"', film) == [
        "sun",
        "clown",
        "turtle",
        "ray",
    ]


@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_autoplay_cycles_all_scenarios_without_stealing_focus(scheme):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        chrome = os.environ.get("SCUBADIVE_TEST_BROWSER", p.chromium.executable_path)
        if not Path(chrome).is_file():
            pytest.skip("Install Playwright Chromium or set SCUBADIVE_TEST_BROWSER")
        browser = p.chromium.launch(executable_path=chrome, headless=True)
        page = browser.new_page(color_scheme=scheme, reduced_motion="no-preference")
        page.clock.install()
        page.goto((build_site.DIST / "index.html").as_uri())
        play, motion = page.locator("#bench-play"), page.locator("#motion-toggle")
        assert (
            page.evaluate("getComputedStyle(document.body).backgroundColor")
            == "rgb(8, 11, 13)"
        )
        motion.click()
        assert (
            play.inner_text() == "Play"
            and page.evaluate("""document.getAnimations().every(a =>
            a.playState !== 'running' || a.effect.getTiming().iterations !== Infinity)""")
        )
        motion.click()
        assert (
            play.inner_text(),
            page.locator(".step-info").get_attribute("aria-live"),
        ) == ("Pause", "off")
        page.locator(".hero-actions a").first.focus()
        selected = page.locator('.scenario-tabs [aria-selected="true"]')
        for title, count in [
            ("Export a PDF", 6),
            ("Find a button", 3),
            ("Test a dialog", 5),
        ]:
            assert selected.inner_text() == title
            page.clock.run_for(2400 * (count - 1))
            assert (
                page.locator("#bench-counter").inner_text()
                == f"Step {count} of {count}"
            )
            page.clock.run_for(3200)
        assert selected.inner_text() == "Export a PDF"
        assert page.locator("#demo-viewport").get_attribute("data-view") == "file"
        assert page.locator(".hero-actions a").first.evaluate(
            "el => el === document.activeElement"
        )
        play.click()
        page.clock.run_for(7000)
        assert page.locator("#demo-viewport").get_attribute("data-view") == "file"
        assert page.locator(".step-info").get_attribute("aria-live") == "polite"
        play.click()
        page.emulate_media(reduced_motion="reduce")
        page.wait_for_function(
            "document.getElementById('bench-play').textContent === 'Play'", timeout=1500
        )
        page.clock.run_for(4000)
        assert page.locator("#demo-viewport").get_attribute("data-view") == "file"
        browser.close()


def test_bench_data_has_no_platform_dependent_floats():
    # Windows' libm differs from macOS and Linux in the last digits of
    # log1p, so a raw float in the demo data made the generated site differ
    # on Windows CI. Every float in the bench must round to 3 places.
    floats = []

    def walk(value):
        if isinstance(value, float):
            floats.append(value)
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(build_site.build_bench())
    assert floats
    assert [f for f in floats if round(f, 3) != f] == []
