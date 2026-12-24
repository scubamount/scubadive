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
        "Export a PDF", "Find a button", "Test a dialog"
    ]
    assert export["prompt"] == "Export this report as a PDF and save it to Documents."
    steps = export["steps"]
    assert [s["view"] for s in steps] == ["file", "export", "pdf", "name", "saved", "documents"]
    assert [s["files"] for s in steps] == [[], [], [], [], ["Reef survey.pdf"], ["Reef survey.pdf"]]
    assert steps[-1]["result"] == "Verified: Reef survey.pdf is in Documents."
    assert all(r["receipt"]["evidence"] == "simulated" for s in steps for r in s["actions"])


def test_visual_assistance_never_clicks_or_changes_the_report():
    guide = build_site.build_bench()["scenarios"][1]
    assert [s["view"] for s in guide["steps"]] == ["toolbar", "chart", "hint"]
    assert all(not s["files"] for s in guide["steps"])
    assert [r["receipt"]["action"] for s in guide["steps"] for r in s["actions"]] == [
        "rect", "circle", "label"
    ]


def test_cancel_checks_an_empty_folder_without_export():
    check = build_site.build_bench()["scenarios"][2]
    assert [s["view"] for s in check["steps"]] == ["export", "pdf", "name", "cancelled", "empty"]
    assert all(not s["files"] for s in check["steps"])
    assert check["steps"][-1]["result"] == "Passed: Cancel left Documents empty."


def test_setup_command_matches_replay(tmp_path, monkeypatch, capsys):
    page = build_site.build_site_outputs()["index.html"].decode()
    snippet = re.search(r'<pre id="cmd-exec"><code>(.*?)</code>', page)
    assert snippet
    args = shlex.split(html.unescape(snippet[1]))
    assert args == [
        "python3", "-m", "scubadive", "exec", "--platform", "memory",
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
            **action["detail"], "effect": row["effect"], "evidence": row["evidence"]
        }
        assert f"{row['effect']} {row['evidence']}" in page
    assert '4</span><span class="label">OS adapters' in page


def test_share_card_uses_the_desktop_illustration():
    page = build_site.build_site_outputs()["index.html"].decode()
    assert build_site.desktop_svg() in page
    assert "Give your AI" in page and "Watch it work" in page and "Run it yourself" in page
    assert "One lands" not in page
    png = (build_site.ASSETS / "og-card.png").read_bytes()
    assert struct.unpack(">II", png[16:24]) == (1200, 630)


def test_design_files_are_unchanged_and_carry_their_licenses():
    record = json.loads((build_site.ROOT / "flame-carbon.json").read_text(encoding="utf-8"))
    assert record["sha256"].keys() == record["files"].keys()
    for name, checksum in record["sha256"].items():
        assert hashlib.sha256((build_site.ROOT / name).read_bytes()).hexdigest() == checksum, name
    notices = (build_site.ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^):]+)\)", notices)
    assert {"flame-carbon.json", "LICENSES/Apache-2.0.txt"} < set(links)
    assert all((build_site.ROOT / link).is_file() for link in links)
    assert "Version 2.0, January 2004" in (build_site.ROOT / "LICENSES" / "Apache-2.0.txt").read_text(encoding="utf-8")


def colours(png):
    """The colours of a print, without its empty cells."""
    width, height = struct.unpack(">II", png[16:24])
    chunks, at = {}, 8
    while at < len(png):
        size, kind = struct.unpack(">I4s", png[at:at + 8])
        chunks[kind] = png[at + 8:at + 8 + size]
        at += size + 12
    rows, stride = zlib.decompress(chunks[b"IDAT"]), 1 - (-width // 4)
    used = {byte >> shift & 3 for y in range(height) for byte in rows[y * stride + 1:(y + 1) * stride] for shift in (0, 2, 4, 6)}
    return {chunks[b"PLTE"][3 * i:3 * i + 3].hex() for i in used if i}


def test_prints_have_the_colours_of_their_ground():
    ink, white, flame, carbon = "080b0d", "ffffff", "ff7839", "3a4147"
    prints = {png.stem: colours(png.read_bytes()) for png in (build_site.ASSETS / "prints").glob("*.png")}
    # On the sun a fish prints ink, and so does the mask of the diver on the boat.
    assert prints["minnow-l-sun"] == prints["minnow-m-sun"] == {ink, flame}
    assert flame in prints["boat"] and flame not in prints["boat-sun"]
    # Behind the white divers the rocks are carbon. Alone they are white.
    assert prints["floor-far-crew"] == prints["floor-mid-crew"] == {ink, carbon}
    assert prints["floor-far"] == prints["floor-mid"] == prints["floor-near"] == {ink, white}
    assert carbon in prints["minnow-d"]
    assert all(white in tones for name, tones in prints.items() if not name.endswith(("-sun", "-crew")) and name != "sun")


def test_prints_fit_the_style_sheet():
    # The style sheet runs through each strip by whole pictures, so its numbers and the files must agree.
    folder = build_site.ASSETS / "prints"
    size = {png.stem: struct.unpack(">II", png.read_bytes()[16:24]) for png in folder.glob("*.png")}
    css = (build_site.ASSETS / "site.css").read_text(encoding="utf-8")
    strips = re.findall(r"^\.critter\.([\w-]+) \{ --cols: (\d+); --rows: (\d+); --frames: (\d+);.*?url\(\"prints/([\w-]+)\.png", css, re.M)
    assert len(strips) == 15
    for kind, cols, rows, frames, name in strips:
        assert kind == name and size[name] == (int(cols) * int(frames), int(rows)), kind
    assert size["boat"] == size["boat-sun"] == (135, 34) and size["bubble"] == (6 * 8, 8)
    assert all(size[name] == size[name.removesuffix("-sun").removesuffix("-crew")] for name in size)
    assert {size[f"floor-{layer}"] for layer in ("far", "mid", "near")} == {(640, 100)}
    assert set(re.findall(r'url\("prints/([\w-]+)\.png"\)', css)) == set(size)
    script = (build_site.ASSETS / "site.js").read_text(encoding="utf-8")
    kinds = {kind for group in re.findall(r"kind: \[([^\]]+)\]", script) for kind in re.findall(r'"([\w-]+)"', group)}
    assert kinds == {kind for kind, *_ in strips}


def test_boat_flies_the_name_in_signal_flags():
    outputs = build_site.build_site_outputs()
    page = outputs["index.html"].decode()
    boat = re.findall(r'<div class="boat" aria-hidden="true">.*', page)
    assert len(boat) == 1
    flown = [re.findall(r'<path class="(\w)" d="([^"]+)"', flag) for flag in re.findall(r"<i style=[^>]+>(<svg.*?</svg>)", boat[0])]
    code = {tuple(map(tuple, parts)): letter for letter, parts in build_site.FLAGS.items()}
    assert "".join(code[tuple(flag)] for flag in flown) == "SCUBADIVE"
    assert all(b'class="boat"' not in html for name, html in outputs.items() if name.endswith(".html") and name != "index.html")


def test_last_screen_links_the_family_on_the_home_page_only():
    outputs = build_site.build_site_outputs()
    page = outputs["index.html"].decode()
    crew = re.search(r'<nav class="sc-crew dark" aria-label="Scuba Labs projects"><canvas aria-hidden="true"></canvas>(.*?)</nav>', page)
    assert crew
    assert re.findall(r'<a href="([^"]+)"[^>]*>([^<]+)</a>', crew[1]) == [
        ("https://scubaos.pages.dev/", "Scuba OS"),
        ("https://scubamount.github.io/scubadive/", "Scubadive"),
        ("https://scubamount.github.io/agent-inflight/", "Agent Inflight"),
        ("https://github.com/scubamount/scuba-replay", "Scuba Replay"),
        ("https://github.com/scubamount/scuba-filter", "Scuba Filter"),
        ("https://github.com/scubamount/model-mesh", "Model Mesh"),
    ]
    assert re.findall(r'aria-current="page">([^<]+)<', crew[1]) == ["Scubadive"]
    assert page.index('id="wiki"') < crew.start() < page.index("<footer")
    for name, html_doc in outputs.items():
        if name.endswith(".html") and name != "index.html":
            assert b"sc-crew" not in html_doc and b"crew.js" not in html_doc and b'class="sea-floor"' in html_doc, name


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
            context = browser.new_context(viewport={"width": width, "height": height}, **options)
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/*", lambda route: route.fulfill(
                path=build_site.DIST / route.request.url.removeprefix(base)
            ) if route.request.url.startswith(base) else route.abort())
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
        first, second = page.locator(".hero h1").evaluate(top), page.locator(".hero h1 .mark").evaluate(top)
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
            words = page.locator(".hero h1").evaluate("el => { const r = document.createRange(); r.selectNodeContents(el); return Math.max(...[...r.getClientRects()].map(q => q.right)); }")
            assert len(line) == 2 and words + 12 < line[0] and line[1] + 12 < page.locator("#bench").evaluate("el => el.getBoundingClientRect().left")
        # The light moves, and Pause motion stops it.
        light = "() => document.querySelector('.hero .rays canvas').toDataURL()"
        before = page.evaluate(light)
        page.wait_for_function("before => document.querySelector('.hero .rays canvas').toDataURL() !== before", arg=before, timeout=4000)
        page.locator("#motion-toggle").click()
        page.wait_for_timeout(300)
        before = page.evaluate(light)
        page.wait_for_timeout(600)
        assert page.evaluate(light) == before
        # The scroll pulls the lines over the text, also while the water rests. Then the words are clean.
        page.evaluate("window.scrollTo({top: innerHeight * .24, behavior: 'instant'})")
        page.wait_for_timeout(1200)
        pulled = page.evaluate(rows)
        assert pulled[1] > text
        # A lost graphics context leaves the last print, also when the page moves.
        page.evaluate("window.lost = contexts.map(c => c.getExtension('WEBGL_lose_context')); lost.forEach(c => c.loseContext())")
        page.evaluate("window.scrollBy({top: 3, behavior: 'instant'})")
        page.wait_for_timeout(400)
        assert page.evaluate(rows)[1] > text
        page.evaluate("lost.forEach(c => c.restoreContext())")
        page.wait_for_timeout(900)
        assert page.evaluate(rows)[1] > text
        page.evaluate("window.scrollTo({top: innerHeight * 1.05, behavior: 'instant'})")
        page.wait_for_timeout(1500)
        assert page.evaluate(rows) is None
        assert not page.locator("#inside .rays, #evidence .rays, #wiki .rays").count()
        # Past the first screen the sun draws nothing, and a new size of the window waits.
        page.evaluate("""() => {
            const c = document.querySelector('.sun-fall').getContext('2d'), draw = c.drawImage;
            window.draws = 0;
            c.drawImage = (...given) => { window.draws += 1; draw.apply(c, given); };
        }""")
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
        poured = []
        for share in (0.6, 0.3, 0):
            page.evaluate("share => window.scrollTo(0, document.documentElement.scrollHeight - innerHeight * (1 + share))", share)
            page.wait_for_timeout(400)
            poured.append(page.evaluate("""() => {
                const el = document.querySelector('.sc-pour'), cells = el.getContext('2d').getImageData(0, 0, el.width, el.height).data;
                return cells.filter((v, i) => i % 4 === 3 && v).length;
            }"""))
        assert poured[0] > 1000 and len(set(poured)) == 1
        assert not errors
        page.context.close()

        # The setting can change while the page is open: nothing loops then, and the light moves again after it.
        page, errors = visit()
        page.wait_for_selector(".has-print.has-sun .sun-fall")
        page.wait_for_timeout(300)
        page.emulate_media(reduced_motion="reduce")
        page.wait_for_function("""() => document.getAnimations().every(a =>
            a.playState !== 'running' || a.effect.getTiming().iterations !== Infinity)""", timeout=2000)
        page.emulate_media(reduced_motion="no-preference")
        page.wait_for_timeout(300)
        before = page.evaluate(light)
        page.wait_for_function("before => document.querySelector('.hero .rays canvas').toDataURL() !== before", arg=before, timeout=4000)
        assert not errors
        page.context.close()

        # Without WebGL the light is drawn, and the sun and the crew are still prints.
        page, errors = visit("""HTMLCanvasElement.prototype.getContext = (get => function (kind, ...rest) {
            return kind === 'webgl2' ? null : get.call(this, kind, ...rest);
        })(HTMLCanvasElement.prototype.getContext);""")
        page.wait_for_selector(".sun-still")
        assert page.locator(".rays > i").count() == 12 and page.locator(".guide-light").count() == 4
        assert not page.locator(".has-print, .has-sun, .sc-crew.live").count() and not errors
        # The still sun lies over the light, the grounds of the words and the white fish.
        assert page.evaluate("""() => {
            const sun = document.querySelector('.sun-still'), below = [...document.querySelectorAll('.hero > :is(.rays, .grounds, .sealife:not(.on-sun))')];
            return below.length === 3 && below.every(el => el.compareDocumentPosition(sun) & Node.DOCUMENT_POSITION_FOLLOWING);
        }""")
        page.context.close()

        # Without scripts the page is complete.
        page, _ = visit(java_script_enabled=False)
        assert page.locator(".sc-crew a").count() == 6 and page.locator(".run-step").count() == 3
        assert page.locator(".sc-crew a").last.bounding_box()["height"] > 200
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
        page = browser.new_page(viewport={"width": width, "height": height},
                                reduced_motion="reduce", color_scheme="light")
        errors = []
        page.on("pageerror", errors.append)
        page.route("**/*", lambda route: route.fulfill(
            path=build_site.DIST / route.request.url.removeprefix(base)
        ) if route.request.url.startswith(base) else route.abort())
        page.goto(base + "index.html")
        page.locator('.hero-actions a[href="#run"]').click()
        assert page.url.endswith("#run")
        assert page.locator("#run-title").evaluate("el => el.getBoundingClientRect().top < innerHeight")
        page.locator(".hero-actions a").first.click()
        assert page.url.endswith("#walkthrough")
        assert page.locator("#walkthrough").evaluate("el => Math.abs(el.getBoundingClientRect().top) < 2")
        story = page.get_by_role("region", name="Export a report as a PDF")
        assert story.get_by_role("heading", level=2).all_text_contents() == ["Export a report as a PDF"]
        assert story.get_by_role("heading", level=3).count() == 4
        stage = page.locator("#walkthrough .viewport")
        assert stage.evaluate("el => el.getBoundingClientRect().bottom <= innerHeight")
        for i, view in enumerate(("export", "pdf", "name", "documents")):
            page.locator(".story-beat").nth(i).evaluate("el => el.scrollIntoView({block:'end'})")
            page.wait_for_function("view => document.querySelector('#walkthrough .viewport').dataset.view === view",
                                   arg=view, timeout=1500)
        assert stage.locator(".file-row").is_visible()
        assert stage.evaluate("el => getComputedStyle(el).transform === 'none'")
        page.locator("#bench").evaluate("el => el.scrollIntoView({block:'center'})")
        step = page.locator("#bench-step")
        assert step.evaluate("el => el.getBoundingClientRect().top >= 0 && "
                             "el.getBoundingClientRect().bottom <= innerHeight")
        play = page.locator("#bench-play")
        assert page.locator("#bench-counter").inner_text() == "Step 1 of 6"
        assert play.inner_text() == "Play"
        assert page.locator("html").evaluate("el => getComputedStyle(el).scrollBehavior") == "auto"
        play.click()
        assert play.inner_text() == "Pause"
        assert play.evaluate("el => document.activeElement === el")
        page.keyboard.press("Enter")
        assert play.inner_text() == "Play"
        controls_y = step.evaluate("el => el.offsetTop")
        for selector in (".export-option", ".pdf-option", ".filename", ".saved-note", ".file-row"):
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
        assert play.inner_text() == "Pause" and page.locator("#bench .file-row").is_visible()
        page.locator("#motion-toggle").click()
        assert page.locator("#motion-toggle").inner_text() == "Play motion" and play.inner_text() == "Play"
        page.emulate_media(reduced_motion="reduce")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("button:visible, a:visible").evaluate_all(
            "els => els.every(el => el.offsetHeight >= 44 && el.offsetWidth >= 44)"
        )
        if width < 600:
            rows = page.locator(".loop-figure li").all()
            assert len(rows) == 4
            first, second = rows[0].bounding_box(), rows[1].bounding_box()
            assert first and second and second["y"] > first["y"]
        page.locator('a[href="wiki/overview.html"]').first.click()
        assert page.locator("html").get_attribute("data-motion") == "paused"
        page.locator('.primary-nav a[href="../index.html#run"]').click()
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
    left = """async ([end, scroll]) => {
        const all = document.documentElement.scrollHeight - innerHeight;
        scrollTo({top: end ? all - scroll : scroll, behavior: "instant"});
        await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
        return end ? document.querySelector("footer").getBoundingClientRect().bottom - innerHeight
                   : -document.querySelector(".site-header").getBoundingClientRect().top;
    }"""
    with playwright.sync_playwright() as p:
        chrome = os.environ.get("SCUBADIVE_TEST_BROWSER", p.chromium.executable_path)
        if not Path(chrome).is_file():
            pytest.skip("Install Playwright Chromium or set SCUBADIVE_TEST_BROWSER")
        browser = p.chromium.launch(executable_path=chrome, headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800}, reduced_motion="no-preference")
        page.route("**/*", lambda route: route.fulfill(
            path=build_site.DIST / route.request.url.removeprefix(base)
        ) if route.request.url.startswith(base) else route.abort())
        page.goto(base + "index.html")
        page.evaluate("document.fonts.ready.then(() => true)")
        for end in (False, True):
            page.evaluate(left, [end, 0])
            page.wait_for_timeout(400)
            assert abs(page.evaluate(left, [end, 0])) < 1
            near, far, before, more = (page.evaluate(left, [end, px]) for px in (120, 240, 600, 700))
            assert 15 < near < 60 and far < 150
            assert abs(more - before - 100) < 1
        # The walkthrough is held back at the start of the page. Its link arrives all the same.
        for start in (0, 60, 160):
            page.evaluate("y => scrollTo({top: y, behavior: 'instant'})", start)
            page.locator(".hero-actions a").first.click()
            page.wait_for_function("Math.abs(document.querySelector('#walkthrough').getBoundingClientRect().top) < 2")
            assert page.evaluate("document.activeElement.id") == "walkthrough"
        page.emulate_media(reduced_motion="reduce")
        assert page.evaluate("getComputedStyle(document.body).paddingBlock") == "0px"
        assert abs(page.evaluate(left, [False, 120]) - 120) < 1
        browser.close()


def test_walkthrough_and_hyperframes_share_export_frames():
    from tools.export_walkthrough import composition

    page = build_site.build_site_outputs()["index.html"].decode()
    frames = re.findall(r'<article class="story-beat" data-view="(\w+)"', page)
    assert frames == ["export", "pdf", "name", "documents"]
    assert 'href="#walkthrough"' in page
    assert len(set(re.findall(' id="([^"]+)"', page))) == len(re.findall(' id="([^"]+)"', page))
    film = composition()
    assert 'data-composition-id="scubadive"' in film
    assert re.findall(r'class="viewport" data-view="(\w+)"', film) == frames
    assert re.findall(r'class="clip" data-start="(\d+)"', film) == ["0", "3", "6", "9"]
    assert 'data-duration="12"' in film
    assert "data:font/woff2;base64," in film and "data:image/png;base64," in film
    assert 'src="https:' not in film and 'url("prints/' not in film
    # Each shot is deeper than the one before.
    assert re.findall(r'<div class="water"><\w+ class="(?:critter )?(\w+)"', film) == ["sun", "clown", "turtle", "ray"]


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
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(8, 11, 13)"
        motion.click()
        assert play.inner_text() == "Play" and page.evaluate("""document.getAnimations().every(a =>
            a.playState !== 'running' || a.effect.getTiming().iterations !== Infinity)""")
        motion.click()
        assert (play.inner_text(), page.locator(".step-info").get_attribute("aria-live")) == ("Pause", "off")
        page.locator(".hero-actions a").first.focus()
        selected = page.locator('.scenario-tabs [aria-selected="true"]')
        for title, count in [("Export a PDF", 6), ("Find a button", 3), ("Test a dialog", 5)]:
            assert selected.inner_text() == title
            page.clock.run_for(2400 * (count - 1))
            assert page.locator("#bench-counter").inner_text() == f"Step {count} of {count}"
            page.clock.run_for(3200)
        assert selected.inner_text() == "Export a PDF"
        assert page.locator("#demo-viewport").get_attribute("data-view") == "file"
        assert page.locator(".hero-actions a").first.evaluate("el => el === document.activeElement")
        play.click()
        page.clock.run_for(7000)
        assert page.locator("#demo-viewport").get_attribute("data-view") == "file"
        assert page.locator(".step-info").get_attribute("aria-live") == "polite"
        play.click()
        page.emulate_media(reduced_motion="reduce")
        page.wait_for_function("document.getElementById('bench-play').textContent === 'Play'", timeout=1500)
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
