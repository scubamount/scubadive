#!/usr/bin/env python3
"""Build the project site under site/dist from the repository.

Everything shown on the site is read from the repository: module inventory and
line counts from scubadive/, limits and events from the package, desktop walkthroughs
from scripted commands on MemoryPlatform and an illustrated editor, and wiki pages
from llm-wiki/. Deterministic output: no timestamps, sorted where needed.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import html
import json
import posixpath
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scubadive import commands as cmd_mod
from scubadive.commands import parse_reply
from scubadive.config import Config
from scubadive.drawings import MAX_CANVASES
from scubadive.executor import DesktopExecutor
from scubadive.geometry import SPEED_PRESETS
from scubadive.platforms.base import MemoryPlatform
from scubadive.protocol import MAX_EVENT_BYTES
from scubadive.records import receipt

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
ASSETS = SITE / "assets"  # Original walkthrough and card exporters.
DIST = SITE / "dist"
PACKED = DIST / "assets"
WIKI = ROOT / "llm-wiki"
REPO_URL = "https://github.com/scubamount/scubadive"
BLOB_URL = REPO_URL + "/blob/main/"
SITE_URL = "https://scubamount.github.io/scubadive/"
LABS_URL = "https://scubalabs.pages.dev/"
# Whoever shows a link preview keeps the picture by its address, so a new card has a new one.
OG_IMAGE = f"assets/og-card-{hashlib.sha256((PACKED / 'og-card.png').read_bytes()).hexdigest()[:12]}.png"
OG_IMAGE_URL = SITE_URL + OG_IMAGE
OG_IMAGE_ALT = (
    "Scubadive: Give your AI a desktop. A pointer selects a document in a file window."
)

ROLE_OVERRIDES = {
    "scubadive/__init__.py": "Public exports and package version",
    "scubadive/__main__.py": "python -m scubadive entry",
    "scubadive/cli.py": "Argument parser and subcommands",
    "scubadive/commands.py": "Command dataclass, parser, validator, and reply splitter",
    "scubadive/config.py": "Config and ModelSpec dataclasses with TOML/JSON loading",
    "scubadive/drawings.py": "Glass drawing nodes, canvases, ink strokes, and dismissal",
    "scubadive/executor.py": "DesktopExecutor: dispatch, hold state, timing, confirmation",
    "scubadive/geometry.py": "Picture, colors, coordinates, speeds, and identifiers",
    "scubadive/models.py": "Echo, OpenAI-compatible, command, and script providers",
    "scubadive/prompts.py": "System prompt carrying the command-language contract",
    "scubadive/protocol.py": "Scubadive v1 event tuples, 65,536-byte frames, decoder",
    "scubadive/server.py": "Threaded HTTP engine over Session",
    "scubadive/session.py": "Model replies, command execution and optional vision",
    "scubadive/store.py": "SQLite task store with locked public methods",
    "scubadive/codec.py": "PCM/Opus checks, Annex B parsing, frame-token estimate",
    "scubadive/doctor.py": "Checks the helpers for live input and capture, and prints each fix",
    "scubadive/records.py": "Action records without command text or images; replay sends no input",
    "scubadive/platforms/__init__.py": "Platform detection and factory",
    "scubadive/platforms/base.py": "Platform protocol, capabilities, MemoryPlatform",
    "scubadive/platforms/macos.py": "Quartz input, screencapture PNGs and AppKit image clipboard",
    "scubadive/platforms/_coregraphics.py": "Direct macOS display and input bindings",
    "scubadive/platforms/linux.py": "ydotool on Wayland (Hyprland, KDE, GNOME), xdotool on X11",
    "scubadive/platforms/wsl.py": "PowerShell and User32 interop",
    "scubadive/platforms/windows.py": "Windows capability profile over the WSL backend",
}

GRAMMAR = [
    (
        "pointer",
        "Pointer",
        "Positions start at the top left corner of the screen. With a plus or minus sign, the pointer moves from where it is.",
        [
            (
                "move X,Y [SPEED]",
                "Absolute coordinates; SPEED is deliberate, balanced, fast, or a rate >= 1 pt/s",
            ),
            ("move +DX,-DY [SPEED]", "Relative offset from the current pointer"),
            (
                "click [left|right|middle] [single|double|triple] [X,Y]",
                "Optional point moves first; a plain left click dismisses the annotation under the pointer",
            ),
            (
                "drag X1,Y1 X2,Y2 [left|right|middle] [SPEED]",
                "Press, move through the path, release",
            ),
            ("scroll scrollDY[,scrollDX]", "Integer pixel deltas"),
            ("down [left|right|middle]", "Press and hold a mouse button"),
            (
                "up [left|right|middle] [X,Y]",
                "Release a held button, optionally moving first",
            ),
        ],
    ),
    (
        "keyboard",
        "Keyboard",
        "Keys and modifiers stay held across commands until release clears them.",
        [
            (
                "press KEY [MILLISECONDS]",
                "Tap a key or a +-joined combo such as command+c",
            ),
            ("hold KEY", "Hold a key or modifier"),
            (
                "release",
                "Clear every held key, modifier, and mouse button; takes no arguments",
            ),
            ("text TEXT", "Type literal text; requires no held keys or modifiers"),
            (
                "hotkey KEY|SYMBOLIC",
                "Key combo. Native adapters reject symbolic hotkeys.",
            ),
            ("symbolic SYMBOLIC", "Requires symbolic hotkey support on the platform"),
        ],
    ),
    (
        "drawings",
        "Drawings",
        "Annotations are stored as data and don’t appear on your screen. Colors accept names, #RRGGBB, or #RRGGBBAA.",
        [
            (
                "platter X1,Y1,X2,Y2 [tint COLOR] [radius N] [id NAME]",
                "Translucent annotation in picture points",
            ),
            (
                "rect X1,Y1,X2,Y2 [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME]",
                "Nonempty top-left to bottom-right rectangle",
            ),
            (
                "line X1,Y1,X2,Y2 [COLOR] [stroke COLOR] [width N] [id NAME]",
                "Two distinct endpoints",
            ),
            (
                "polyline X1,Y1 X2,Y2 ... [width N] [id NAME]",
                "Connected stroke through points",
            ),
            (
                "circle CX,CY,R [COLOR] [fill COLOR] [stroke COLOR] [width N] [id NAME]",
                "Radius must fit inside the picture",
            ),
            (
                "arc CX,CY,R,START,END [COLOR] [stroke COLOR] [width N] [id NAME]",
                "Angles in degrees; radius must fit inside the picture",
            ),
            (
                'label X,Y [COLOR] [style STYLE | size N] [font "NAME"] [emphasized] [id NAME] : TEXT',
                "Text annotation with AppKit text styles",
            ),
        ],
    ),
    (
        "ink",
        "Ink",
        "A separate ink layer per canvas. Tool sizes run from @1 to @10000.",
        [
            ("pen2..pen7 [COLOR] [@N] down|move|up X,Y ...", "Marker pens"),
            ("text1 [COLOR] [SIZE] X,Y:TEXT", "Only text1 accepts text"),
            (
                "eraser move X,Y ...",
                "Erase strokes whose points fall near the eraser path",
            ),
            (
                "selection copy | cut | paste [X,Y]",
                "Duplicate, remove, or paste selected strokes",
            ),
            (
                "bg on [COLOR] | bg off | bg move|down|up [X,Y]",
                "Text background controls",
            ),
            ("clearAnnotations", "Clear desktop drawings and ink"),
        ],
    ),
    (
        "timing",
        "Timing",
        "Pause between commands. On a Mac, confirm holds a click back for the time you set.",
        [
            ("sleep", "No-op"),
            (
                "sleepMILLISECONDS",
                "sleep250, sleep 250, and sleepMilliseconds 250 all work",
            ),
            (
                "wait TIMESTAMP",
                "Sleep until a finite, nonnegative monotonic timestamp in seconds",
            ),
            (
                "confirm MILLISECONDS X,Y",
                "Only on a Mac: the next click after that time goes to this point",
            ),
            ("confirm cancel", "Dismiss a pending confirmation"),
        ],
    ),
    (
        "screens",
        "Screens & session",
        "Screenshots, canvas listing, task state, and session control.",
        [
            ("screenshot", "Capture the display"),
            (
                "screenshotToClipboard",
                "Requires an adapter with image clipboard support",
            ),
            ("screenshotRegion X1,Y1,X2,Y2", "Capture a region"),
            (
                "screenshotRegionToClipboard X1,Y1,X2,Y2",
                "Requires an adapter with image clipboard support",
            ),
            ("canvas.list", "List up to 32 attached canvases"),
            ("task activate|dismiss|finish TASK_ID [reason]", "Update task state"),
            ("hangup | stop", "End the session"),
            ("inspect", "Report pointer, holds, and drawing count"),
        ],
    ),
]


# Repository facts


def count_test_functions() -> int:
    total = 0
    for path in sorted((ROOT / "scubadive" / "tests").glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            ) and node.name.startswith("test_"):
                total += 1
    return total


def module_inventory() -> tuple[list[dict[str, Any]], int, int]:
    modules: list[dict[str, Any]] = []
    pkg_lines = 0
    test_lines = 0
    for path in sorted((ROOT / "scubadive").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        lines = len(text.splitlines())
        if "tests" in path.parts:
            test_lines += lines
            continue
        pkg_lines += lines
        tree = ast.parse(text)
        doc = ast.get_docstring(tree) or ""
        role = ROLE_OVERRIDES.get(rel) or (doc.splitlines()[0] if doc else "")
        modules.append({"path": rel, "role": role, "lines": lines})
    modules.sort(key=lambda m: (-m["lines"], m["path"]))
    return modules, pkg_lines, test_lines


def evidence_facts() -> tuple[int, str]:
    files = [p for p in (ROOT / "rea-evidence").rglob("*") if p.is_file()]
    size = sum(p.stat().st_size for p in files)
    return len(files), f"{size / (1024 * 1024):.1f} MiB"


def parse_python_requirement() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'requires-python\s*=\s*"([^"]+)"', text)
    return m.group(1).lstrip(">=") if m else "3.11+"


# The script drives MemoryPlatform. The editor and its folder exist only in this demo.
EXPORT = ("export", "Open File and highlight Export.", "click 92,60")
PDF = ("pdf", "Choose PDF as the export format.", "click 126,165\nclick 296,165")
NAME = ("name", "Name the file Reef survey.pdf.", "text Reef survey")
FOLDER = "click 552,73"
BENCH_SCENARIOS = [
    (
        "automation",
        "Export a PDF",
        "Export this report as a PDF and save it to Documents.",
        [
            ("file", "Find the File menu in the report editor.", "move 92,60"),
            EXPORT,
            PDF,
            NAME,
            ("saved", "Save the PDF to Documents.", "click 431,252"),
            ("documents", "Verified: Reef survey.pdf is in Documents.", FOLDER),
        ],
    ),
    (
        "guide",
        "Find a button",
        "Show me where to insert a chart. Don’t change the report.",
        [
            (
                "toolbar",
                "Look at the toolbar above the report.",
                "rect 56,78,470,110 red",
            ),
            ("chart", "Find the three vertical bars.", "circle 271,94,18 red"),
            (
                "hint",
                "That’s Insert chart. The report hasn’t changed.",
                "label 223,138 red : Insert chart",
            ),
        ],
    ),
    (
        "testing",
        "Test a dialog",
        "Check that cancelling an export leaves Documents empty.",
        [
            EXPORT,
            PDF,
            NAME,
            ("cancelled", "Cancel instead of saving the file.", "click 324,252"),
            ("empty", "Passed: Cancel left Documents empty.", FOLDER),
        ],
    ),
]


def editor_state(events: list[tuple]) -> tuple[str, list[str]]:
    """Read the simulated app's state from received events, not the requested step."""
    view, name = "editor", ""
    files: list[str] = []
    for kind, *args in events:
        if kind == "type_text" and view == "pdf":
            name = args[0]
            view = "name"
        elif kind == "click":
            point = tuple(args[-2:])
            if point == (92, 60) and view == "editor":
                view = "export"
            elif point == (126, 165) and view == "export":
                view = "formats"
            elif point == (296, 165) and view == "formats":
                view = "pdf"
            elif point == (431, 252) and view == "name":
                files.append(name + ".pdf")
                view = "saved"
            elif point == (324, 252) and view == "name":
                view = "cancelled"
            elif point == (552, 73) and view in ("saved", "cancelled"):
                view = "documents" if files else "empty"
            else:
                raise ValueError(f"Unexpected click at {point} in {view}")
    return view, files


def build_bench() -> dict[str, Any]:
    scenarios = []
    for key, title, prompt, script in BENCH_SCENARIOS:
        platform = MemoryPlatform()
        executor = DesktopExecutor(platform)
        pic = platform.picture()
        steps = []
        for view, result, source in script:
            commands, error = parse_reply(source, pic)
            if error:
                raise ValueError(error)
            actions = []
            for command, response in zip(
                commands, executor.execute_reply(commands, pic), strict=True
            ):
                if not response.ok:
                    raise ValueError(response.error)
                actions.append(
                    {
                        "command": command.raw,
                        "detail": response.detail,
                        "receipt": receipt(platform.name, response),
                    }
                )
            screen, files = editor_state(platform.events)
            expected = "editor" if key == "guide" or view == "file" else view
            if screen != expected or (files and files != ["Reef survey.pdf"]):
                raise ValueError(f"Unexpected demo state: {screen} {files}")
            pointer = platform.pointer()
            steps.append(
                {
                    "view": view,
                    "result": result,
                    "actions": actions,
                    "pointer": [pointer.x, pointer.y],
                    "files": files,
                }
            )
        scenarios.append({"id": key, "title": title, "prompt": prompt, "steps": steps})
    return _rounded({"scenarios": scenarios})


def _rounded(value: Any) -> Any:
    """Round floats to 3 places so the site is byte-identical on every OS.
    Windows' libm differs from macOS and Linux in the last digits of log1p,
    which the move durations use."""
    if isinstance(value, float):
        return round(value, 3)
    if isinstance(value, dict):
        return {k: _rounded(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_rounded(v) for v in value]
    return value


# Markdown renderer for the wiki and repo docs

ARROW_SVG = '<svg class="arrow" viewBox="0 0 20 12" role="img" aria-label="to"><path d="M1 6h16M12 1l5 5-5 5"/></svg>'


def slugify(text: str) -> str:
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*_~]", "", text)
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "section"


def split_table_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    cells: list[str] = []
    cur: list[str] = []
    in_code = False
    for ch in s:
        if ch == "`":
            in_code = not in_code
            cur.append(ch)
        elif ch == "|" and not in_code:
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    cells.append("".join(cur).strip())
    return cells


class LinkResolver:
    def __init__(self, manifest_pages: set[str]):
        self.manifest_pages = manifest_pages
        self._dist_files: set[str] = set()

    def map_target(self, url: str, src_rel: str, page_dir: str) -> tuple[str, bool]:
        """Return (href, external)."""
        if not url:
            return "", False
        if re.match(r"^[a-z][a-z0-9+.-]*:", url) or url.startswith("#"):
            external = url.startswith("http://") or url.startswith("https://")
            return url, external
        path, hashmark, anchor = url.partition("#")
        suffix = ("#" + anchor) if hashmark else ""
        src_dir = posixpath.dirname(src_rel)
        resolved = (
            posixpath.normpath(posixpath.join(src_dir, path)) if path else src_rel
        )
        name = posixpath.basename(resolved)
        if resolved.endswith(".md"):
            if resolved.startswith("llm-wiki/") and name in self.manifest_pages:
                target = f"wiki/{name[:-3]}.html"
            elif resolved == "docs/PROTOCOL.md":
                target = "docs/protocol.html"
            elif resolved == "docs/ARCHITECTURE.md":
                target = "docs/architecture.html"
            elif resolved == "FINDINGS.md":
                target = "findings.html"
            elif resolved == "README.md" and not anchor:
                target = "index.html"
            elif resolved == "DESIGN.md":
                target = BLOB_URL + "DESIGN.md"
                return target + suffix, True
            else:
                return BLOB_URL + resolved + suffix, True
            return posixpath.relpath(target, page_dir or ".") + suffix, False
        repo_file = ROOT / resolved
        if path and repo_file.exists():
            if resolved.startswith("site/dist/"):
                return posixpath.relpath(
                    resolved[len("site/dist/") :], page_dir or "."
                ), False
            return BLOB_URL + resolved + suffix, True
        if not page_dir:
            return url, False
        return url, False


def make_inline(
    resolver: LinkResolver, src_rel: str, page_dir: str, anchors: dict[str, str]
):
    def resolve_link(url: str) -> tuple[str, bool]:
        return resolver.map_target(url, src_rel, page_dir)

    def inline(text: str) -> str:
        escaped = html.escape(text, quote=False)
        tokens: list[str] = []

        def stash(fragment: str) -> str:
            tokens.append(fragment)
            return f"\x00{len(tokens) - 1}\x00"

        escaped = re.sub(
            r"`([^`]+)`",
            lambda m: stash(f"<code>{m.group(1)}</code>"),
            escaped,
        )

        def link_repl(m: re.Match[str]) -> str:
            label = m.group(1)
            raw_url = html.unescape(m.group(2))
            href, external = resolve_link(raw_url)
            attrs = f'href="{html.escape(href, quote=True)}"'
            if external:
                attrs += ' target="_blank" rel="noopener"'
            return f"<a {attrs}>{label}</a>"

        escaped = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link_repl, escaped)
        escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
        escaped = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", escaped)

        def restore(value: str) -> str:
            prev = None
            while prev != value:
                prev = value
                value = re.sub(
                    r"\x00(\d+)\x00", lambda m: tokens[int(m.group(1))], value
                )
            return value

        # Neither typeface has this arrow.
        return restore(escaped).replace("→", ARROW_SVG)

    return inline


def open_pairs(text: str) -> str:
    """Display type is set tight and in capitals. These pairs would touch, so
    the first letter of each gets a little more room."""
    parts = re.split(r"(<code>.*?</code>|<[^>]+>|&[^;]+;)", text)
    parts[::2] = [
        re.sub(
            r"(?i)k(?=t)|l(?=a)|[er](?=a)|e(?=x)",
            r'<span class="sc-open">\g<0></span>',
            p,
        )
        for p in parts[::2]
    ]
    return "".join(parts)


def render_markdown(
    text: str,
    src_rel: str,
    out_rel: str,
    resolver: LinkResolver,
    manifest_pages: set[str],
) -> tuple[str, list[tuple[int, str, str]]]:
    page_dir = posixpath.dirname(out_rel)
    inline = make_inline(resolver, src_rel, page_dir, {})
    lines = text.splitlines()
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    anchors: dict[str, str] = {}
    i = 0

    def unique_slug(title: str) -> str:
        base = slugify(title)
        slug = base
        n = 2
        while slug in anchors:
            slug = f"{base}-{n}"
            n += 1
        anchors[slug] = title
        return slug

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            i += 1
            code_lines: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            cls = f' class="language-{html.escape(lang)}"' if lang else ""
            code = html.escape("\n".join(code_lines))
            # The site's own mono has no box-drawing characters, so a text
            # diagram keeps the reader's system mono.
            diagram = ' class="diagram"' if re.search(r"[\u2500-\u25ff]", code) else ""
            out.append(f"<pre{diagram}><code{cls}>{code}</code></pre>")
            continue

        if not stripped:
            i += 1
            continue

        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            title = m.group(2).strip()
            slug = unique_slug(title)
            shown = open_pairs(inline(title)) if level == 1 else inline(title)
            out.append(f'<h{level} id="{slug}">{shown}</h{level}>')
            if level in (2, 3):
                toc.append((level, slug, title))
            i += 1
            continue

        if re.match(r"^([-*_])\1{2,}\s*$", stripped):
            out.append("<hr>")
            i += 1
            continue

        if (
            stripped.startswith("|")
            and i + 1 < len(lines)
            and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1])
        ):
            header = split_table_row(lines[i])
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_table_row(lines[i]))
                i += 1
            parts = ['<div class="table-scroll"><table><thead><tr>']
            for cell in header:
                parts.append(f"<th>{inline(cell)}</th>")
            parts.append("</tr></thead><tbody>")
            for row in rows:
                parts.append("<tr>")
                for cell in row:
                    parts.append(f"<td>{inline(cell)}</td>")
                parts.append("</tr>")
            parts.append("</tbody></table></div>")
            out.append("".join(parts))
            continue

        if stripped.startswith(">"):
            quote: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(quote))}</p></blockquote>")
            continue

        list_re = re.compile(r"^(\s*)([-*+]|\d+\.)\s+(.*)$")
        if list_re.match(line):
            block: list[str] = []
            while i < len(lines):
                cur = lines[i]
                if list_re.match(cur):
                    block.append(cur)
                    i += 1
                    continue
                if cur.strip() == "":
                    break
                if cur.startswith((" ", "\t")):
                    if block:
                        block[-1] = block[-1] + " " + cur.strip()
                    i += 1
                    continue
                break
            out.append(render_list(block, list_re, inline))
            continue

        para: list[str] = []
        while i < len(lines):
            cur = lines[i]
            s = cur.strip()
            if not s:
                break
            if s.startswith(("```", "#", "|", ">")):
                break
            if list_re.match(cur):
                break
            if re.match(r"^([-*_])\1{2,}\s*$", s):
                break
            para.append(s)
            i += 1
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")

    return "\n".join(out), toc


def render_list(block: list[str], list_re: re.Pattern[str], inline) -> str:
    roots: list[dict[str, Any]] = []
    stack: list[tuple[int, dict[str, Any]]] = []
    for line in block:
        m = list_re.match(line)
        if not m:
            if stack:
                stack[-1][1]["content"] += " " + line.strip()
            continue
        indent = len(m.group(1).expandtabs(4))
        tag = "ol" if m.group(2)[0].isdigit() else "ul"
        node = {"tag": tag, "content": m.group(3), "children": []}
        while stack and indent < stack[-1][0]:
            stack.pop()
        if not stack or indent > stack[-1][0]:
            if stack:
                stack[-1][1]["children"].append(node)
            else:
                roots.append(node)
            stack.append((indent, node))
        else:
            stack.pop()
            if stack:
                stack[-1][1]["children"].append(node)
            else:
                roots.append(node)
            stack.append((indent, node))

    def render(nodes: list[dict[str, Any]]) -> str:
        if not nodes:
            return ""
        tag = nodes[0]["tag"]
        parts = [f"<{tag}>"]
        for node in nodes:
            parts.append(
                f"<li>{inline(node['content'])}{render(node['children'])}</li>"
            )
        parts.append(f"</{tag}>")
        return "".join(parts)

    # Consecutive roots of different tags close into separate lists.
    html_parts: list[str] = []
    group: list[dict[str, Any]] = []
    for node in roots:
        if group and group[-1]["tag"] != node["tag"]:
            html_parts.append(render(group))
            group = []
        group.append(node)
    if group:
        html_parts.append(render(group))
    return "".join(html_parts)


# Page shells


def badge_svg() -> str:
    """The project's badge, cropped to the mask. The name beside it is text."""
    source = (ROOT / "docs" / "brand" / "badge-dark.svg").read_text(encoding="utf-8")
    drawing = source.partition("</desc>")[2].partition("</svg>")[0]
    return f'<svg viewBox="3 15 58 35" width="46" height="28" aria-hidden="true">{drawing}</svg>'


def brand(name: str) -> Any:
    """A data file of the design system."""
    return json.loads((ROOT / "docs" / "brand" / name).read_text(encoding="utf-8"))


FLAGS = brand("flags.json")["flags"]


def flag_svg(letter: str) -> str:
    """One signal flag. The style sheet gives the five tones their colours."""
    parts = "".join(
        f'<path class="{tone}" d="{path}"/>' for tone, path in FLAGS[letter]
    )
    return f'<svg viewBox="0 0 8 8">{parts}</svg>'


def dressed_line(word: str) -> str:
    """The name in signal flags on one line: up from the bow to the mast, and down to the stern."""
    up = (len(word) + 1) // 2
    down = len(word) - up
    flags = []
    for i, letter in enumerate(word):
        rise = (i + 0.5) / up if i < up else (len(word) - i - 0.5) / down
        flags.append(
            f'<i style="--x:{(i + 0.5) / len(word):.4f};--t:{rise:.3f}">{flag_svg(letter)}</i>'
        )
    mast = up / len(word) * 100
    return (
        f'<div class="rig"><svg class="line" viewBox="0 0 100 100" preserveAspectRatio="none">'
        f'<path d="M0 100 {mast:.2f} 0 100 100"/></svg>{"".join(flags)}</div>'
    )


WIKI_GROUPS = [
    (
        "Guides",
        ["overview.md", "agent-guide.md", "architecture.md", "command-language.md"],
    ),
    ("Topics", ["models.md", "platforms.md", "recipes.md", "glossary.md"]),
    (
        "Reference",
        [
            "reference-cli.md",
            "reference-config.md",
            "reference-events.md",
            "reference-errors.md",
            "reference-schema.md",
            "reference-tests.md",
            "reference-symbols.md",
        ],
    ),
]


PROJECTS = {
    "scuba-os": "https://scubaos.pages.dev/",
    "scubadive": SITE_URL,
    "agent-inflight": "https://scubamount.github.io/agent-inflight/",
    "scuba-replay": "https://github.com/scubamount/scuba-replay",
    "scuba-filter": "https://github.com/scubamount/scuba-filter",
    "model-mesh": "https://github.com/scubamount/model-mesh",
}


def project_signs() -> str:
    projects = {
        project["id"]: project for project in brand("manifest.json")["projects"]
    }
    links = []
    for project, url in PROJECTS.items():
        current = ' aria-current="page"' if project == "scubadive" else ""
        links.append(
            f'<a href="{url}"{current}><img src="assets/signs/{project}.svg" width="100" height="100" alt="">{projects[project]["name"]}</a>'
        )
    return f"""
  <div class="sc-end dark">
    <div class="sea-floor back" aria-hidden="true"><i class="far"></i><i class="mid"></i></div>
    <p class="sc-name">Scubadive</p>
    <nav class="project-signs" aria-label="Scuba Labs projects">{"".join(links)}</nav>
    <div class="sea-floor front" aria-hidden="true"><i class="near"></i></div>
  </div>"""


def page_label(page: str) -> str:
    """Name a wiki page by its own heading. The group already says "Reference"."""
    heading = (
        (WIKI / page).read_text(encoding="utf-8").splitlines()[0].removeprefix("# ")
    )
    name = re.sub(r"\s*\(.*\)$", "", heading.removeprefix("Reference: "))
    return name[:1].upper() + name[1:]


def page_summary(description: str) -> str:
    """The section intro says reference pages are generated; each row needn't."""
    text = description.removeprefix("Auto-generated ")
    return text[:1].upper() + text[1:]


DOC_PAGES = [
    ("docs/protocol.html", "docs/PROTOCOL.md", "Protocol contract"),
    ("docs/architecture.html", "docs/ARCHITECTURE.md", "Architecture"),
    ("findings.html", "FINDINGS.md", "Reverse-engineering findings"),
]


def page_shell(
    *,
    title: str,
    description: str,
    body: str,
    out_rel: str,
    sidebar: str = "",
    body_class: str = "",
) -> str:
    root = "../" if "/" in out_rel else ""
    page_url = SITE_URL if out_rel == "index.html" else SITE_URL + out_rel
    # The home page starts in the air, and ends on the rocks with the project signs.
    # The other pages have the rocks alone.
    sky = home_css = start = stop = ""
    first = f"{root}index.html"
    rocks = '\n<div class="sea-floor" aria-hidden="true"><i class="far"></i><i class="mid"></i><i class="near"></i></div>'
    if body_class == "home":
        # The sun stands behind all swells, and the boat between them.
        sky = (
            '\n  <div class="sky" aria-hidden="true"><div class="sun"></div></div>'
            '\n  <div class="surf" aria-hidden="true"><i class="back"></i><i class="mid"></i></div>'
            f'\n  <div class="boat" aria-hidden="true">{dressed_line("SCUBADIVE")}</div>'
            '\n  <div class="surf" aria-hidden="true"><i class="front"></i><i class="foam"></i></div>'
        )
        home_css = "".join(
            f'\n  <link rel="stylesheet" href="{root}assets/{name}.css">'
            for name in ("ends", "scene")
        )
        rocks = ""
        # It also comes to rest softly at both ends (see ends.css).
        start, stop = " sc-start", " sc-stop"
        # Its menu goes to its own parts, and does not load it again.
        first = ""
    nav = f"""
<header class="site-header{start}" id="top">{sky}
  <div class="container">
    <a class="wordmark" href="{root}index.html" aria-label="Scubadive home"><img src="{root}assets/mark-header.svg" width="44" height="37" alt=""><span>scubadive</span></a>
    <nav class="primary-nav" aria-label="Primary">
      <a href="{first}#run">Run</a>
      <a href="{first}#language">Language</a>
      <a href="{first}#inside">Loop</a>
      <a href="{first}#evidence">Evidence</a>
      <a href="{first}#wiki">Wiki</a>
      <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a>
    </nav>
    <button class="motion-toggle" id="motion-toggle" type="button"><span class="to-pause">Pause motion</span><span class="to-play">Play motion</span></button>
  </div>
</header>"""
    footer = f"""{rocks}
<footer class="site-footer{stop}">
  <div class="container">
    <p>Scubadive lets an AI model use your desktop. The code is MIT licensed.</p>
    <nav aria-label="Footer">
      <a href="{REPO_URL}" target="_blank" rel="noopener">Repository</a>
      <a href="{root}docs/protocol.html">Protocol</a>
      <a href="{root}findings.html">Findings</a>
      <a href="{first}#wiki">Wiki</a>
      <a href="{LABS_URL}" target="_blank" rel="noopener">Part of Scuba Labs</a>
      <a class="ascend" href="#top">Ascend to the surface ↑</a>
    </nav>
  </div>
</footer>"""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description, quote=True)}">
  <link rel="canonical" href="{html.escape(page_url, quote=True)}">
  <meta property="og:title" content="{html.escape(title, quote=True)}">
  <meta property="og:description" content="{html.escape(description, quote=True)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{html.escape(page_url, quote=True)}">
  <meta property="og:site_name" content="Scubadive">
  <meta property="og:image" content="{OG_IMAGE_URL}">
  <meta property="og:image:width" content="1280">
  <meta property="og:image:height" content="640">
  <meta property="og:image:alt" content="{html.escape(OG_IMAGE_ALT, quote=True)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title, quote=True)}">
  <meta name="twitter:description" content="{html.escape(description, quote=True)}">
  <meta name="twitter:image" content="{OG_IMAGE_URL}">
  <meta name="twitter:image:alt" content="{html.escape(OG_IMAGE_ALT, quote=True)}">
  <meta name="theme-color" content="#12181B">
  <meta name="color-scheme" content="dark">
  <link rel="icon" type="image/svg+xml" href="{root}assets/favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="{root}assets/favicon-32.png">
  <link rel="apple-touch-icon" href="{root}assets/touch-icon.png">
  <link rel="preload" href="{root}assets/fonts/host-grotesk.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{root}assets/tokens.css">{home_css}
  <link rel="stylesheet" href="{root}assets/site.css">
  <script>
    /* After the style sheets: with a script here, Safari too waits for them before it runs site.js. */
    try {{
      if (localStorage.getItem("scubadive-motion") === "paused")
        document.documentElement.dataset.motion = "paused";
    }} catch {{ /* The motion button also works without storage. */ }}
  </script>
</head>
<body class="{body_class}">
<a class="skip-link" href="#main">Skip to main content</a>
{nav}
{body}
{footer}
<script src="{root}assets/site.js" defer></script>
</body>
</html>
"""


def sidebar_html(out_rel: str, descriptions: dict[str, str]) -> str:
    page_dir = posixpath.dirname(out_rel)

    def link(target: str, label: str, desc: str = "") -> str:
        href = posixpath.relpath(target, page_dir or ".")
        current = ' aria-current="page"' if target == out_rel else ""
        sub = f'<span class="page-desc">{html.escape(desc)}</span>' if desc else ""
        return f'<li><a href="{href}"{current}>{html.escape(label)}{sub}</a></li>'

    parts = ['<nav class="wiki-sidebar" aria-label="Documentation">']
    for heading, pages in WIKI_GROUPS:
        parts.append(f"<h2>{html.escape(heading)}</h2><ul>")
        for page in pages:
            target = f"wiki/{page[:-3]}.html"
            parts.append(
                link(target, page_label(page), page_summary(descriptions.get(page, "")))
            )
        parts.append("</ul>")
    parts.append("<h2>Documents</h2><ul>")
    for target, src, label in DOC_PAGES:
        parts.append(link(target, label, src))
    parts.append("</ul>")
    parts.append(
        f"<h2>Site</h2><ul>{link('index.html', 'Home', 'Overview, desktop demos, and source facts')}</ul>"
    )
    parts.append("</nav>")
    return "".join(parts)


# Home page


def depth_tag(depth: int, label: str) -> str:
    return f'<p class="depth-tag"><span class="depth-value">{depth:02d} m</span><span>{html.escape(label)}</span></p>'


def two_lines(title: str) -> str:
    """A display heading. The bar marks where its second line starts."""
    return " <br>".join(open_pairs(html.escape(part)) for part in title.split("|"))


def marked(text: str) -> str:
    """A text with the marker on the words in square brackets."""
    return re.sub(
        r"\[([^\]]+)\]", r'<mark class="sc-mark">\1</mark>', html.escape(text)
    )


def figure(value: str, label: str) -> str:
    return f'<div class="figure"><span class="value">{html.escape(value)}</span><span class="label">{html.escape(label)}</span></div>'


def desktop_svg(prefix: str = "") -> str:
    source = (ROOT / "tools" / "desktop.svg").read_text(encoding="utf-8").strip()
    # Each inline editor needs its own paint servers and symbol references.
    return (
        source.replace('id="', f'id="{prefix}')
        .replace('href="#', f'href="#{prefix}')
        .replace("url(#", f"url(#{prefix}")
    )


WALKTHROUGH = [
    (
        "export",
        "Find|Export.",
        "You ask for a PDF. The model looks at the screen, opens File and [finds Export.]",
    ),
    (
        "pdf",
        "Choose|PDF.",
        "The model [picks PDF] from the export options. The dialog shows where the file will go: Documents.",
    ),
    (
        "name",
        "Name the|report.",
        "Scubadive types “Reef survey”. The editor adds .pdf. In a live run, [you review the Save click] before it happens.",
    ),
    (
        "documents",
        "Check|the folder.",
        "The model opens the simulated Documents folder, and [Reef survey.pdf is there.]",
    ),
]


def build_walkthrough(trace: dict[str, Any]) -> str:
    steps = {s["view"]: s for s in trace["steps"]}
    beats = []
    for i, (view, title, text) in enumerate(WALKTHROUGH, 1):
        # While the name is visible the pointer approaches the next click for review.
        x, y = steps["saved" if view == "name" else view]["pointer"]
        beats.append(f"""<article class="story-beat" data-view="{view}" data-x="{x}" data-y="{y}"{" data-active" if i == 1 else ""}>
          <div>{depth_tag(5, "Safety stop") if i == 1 else ""}
            <span class="folio">PDF export, step {i} of {len(WALKTHROUGH)}</span>
            <h3>{two_lines(title)}</h3>
            <p>{marked(text)}</p>
          </div>
        </article>""")
    return f"""
<section class="sc-start" id="walkthrough" tabindex="-1" data-depth="5" aria-labelledby="walkthrough-title">
  <h2 class="visually-hidden" id="walkthrough-title">Export a report as a PDF</h2>
  <div class="container story-grid">
    <div class="story-pin">
      <div class="stage-art" aria-hidden="true"></div>
      <figure class="story-stage">
        <div class="viewport" data-view="export">{desktop_svg("story-")}</div>
        <figcaption><span>Simulated desktop</span><a href="#run"><span>Skip to setup ↓</span></a></figcaption>
      </figure>
    </div>
    <div class="story-copy">{"".join(beats)}</div>
  </div>
</section>
"""


def build_index(
    *,
    modules: list[dict[str, Any]],
    pkg_lines: int,
    test_lines: int,
    tests: int,
    evidence_count: int,
    evidence_size: str,
    bench: dict[str, Any],
    manifest_pages: list[dict[str, Any]],
) -> str:
    python_req = parse_python_requirement()
    descriptions = {p["path"]: p["description"] for p in manifest_pages}
    bench_json = json.dumps(bench, separators=(",", ":")).replace("</", "<\\/")

    trace = bench["scenarios"][0]
    first = trace["steps"][0]
    tabs = "".join(
        f'<button type="button" role="tab" id="tab-{s["id"]}" data-scenario="{s["id"]}" '
        f'aria-controls="panel-bench" aria-selected="{str(i == 0).lower()}" '
        f'tabindex="{0 if i == 0 else -1}">{html.escape(s["title"])}</button>'
        for i, s in enumerate(bench["scenarios"])
    )
    # The gauge reads 0 to 40 m: a tick for every 2 m, a long one for every 10.
    ticks = "".join(f"M7 {depth}h9" for depth in range(2, 40, 2) if depth % 10)
    scale = (
        '<svg viewBox="0 0 16 40" preserveAspectRatio="none">'
        f'<path d="{ticks}"/><path class="long" d="M0 0h16M0 10h16M0 20h16M0 30h16M0 40h16"/></svg>'
        + "".join(
            f'<b style="top:{depth * 5 / 2:.0f}%">{depth}</b>'
            for depth in range(0, 41, 10)
        )
    )
    hero = f"""
<main id="main">
<div class="depth-gauge" aria-hidden="true"><output>00 m</output><div class="scale">{scale}</div><div class="marker"></div><span class="gauge-ata">1.0 ata</span><span class="gauge-alert">Ascend slowly</span></div>
<section class="hero sc-start" data-depth="0">
  <div class="container hero-grid">
    <div class="hero-copy">
      {depth_tag(0, "Surface")}
      <h1>{open_pairs("Give your AI")} <br><span class="mark">{open_pairs("a desktop.")}</span></h1>
      <p>Scubadive lets an AI model see your screen and use your mouse and keyboard. It is open source and written in Python.</p>
      <p class="tagline"><span>Use a local model, and approve each command.</span><a href="#link">For a second computer, try Scubadive Link.</a></p>
      <div class="hero-actions">
        <a class="btn btn--accent" href="#walkthrough"><svg width="13" height="14" viewBox="0 0 13 14" aria-hidden="true"><path d="M1 0 13 7 1 14Z" fill="currentColor"/></svg>Watch it work</a>
        <a class="btn btn--quiet" href="#run">Run it yourself</a>
      </div>
    </div>
    <section class="bench" id="bench" aria-label="Simulated desktop">
      <div class="scenario-tabs" role="tablist" aria-label="Desktop scenarios">{tabs}</div>
      <div class="scenario-panel" id="panel-bench" role="tabpanel" aria-labelledby="tab-automation">
        <p id="request">{html.escape(trace["prompt"])}</p>
        <div class="viewport" data-view="file" id="demo-viewport">
          {desktop_svg()}
          <div class="bench-readout"><span>Simulated desktop</span><code id="bench-command">{html.escape(first["actions"][0]["command"])}</code></div>
        </div>
        <div class="step-info" role="status" aria-live="off" aria-atomic="true">
          <span id="bench-counter">Step 1 of {len(trace["steps"])}</span>
          <span id="bench-result">{html.escape(first["result"])}</span>
        </div>
        <div class="bench-controls">
          <button class="btn btn--small" type="button" id="bench-play">Play</button>
          <button class="btn btn--quiet btn--small" type="button" id="bench-step">Next step</button>
          <button class="btn btn--quiet btn--small" type="button" id="bench-reset">Reset</button>
          <ol class="tape" id="bench-tape" aria-label="Jump to a step"></ol>
        </div>
        <script id="bench-data" type="application/json">{bench_json}</script>
        <noscript>Enable JavaScript to play the desktop examples.</noscript>
      </div>
    </section>
  </div>
</section>
"""

    # Language section
    grammar_tabs = []
    grammar_panels = []
    for idx, (key, label, blurb, rows) in enumerate(GRAMMAR):
        selected = idx == 0
        grammar_tabs.append(
            f'<button type="button" role="tab" id="g-tab-{key}" aria-controls="g-panel-{key}" aria-selected="{"true" if selected else "false"}"'
            + ("" if selected else ' tabindex="-1"')
            + f">{html.escape(label)}</button>"
        )
        items = "".join(
            f"<li><code>{html.escape(code)}</code><span>{html.escape(desc)}</span></li>"
            for code, desc in rows
        )
        grammar_panels.append(
            f'<div class="grammar-panel" id="g-panel-{key}" role="tabpanel" aria-labelledby="g-tab-{key}"{" hidden" if not selected else ""}>'
            f'<p>{html.escape(blurb)}</p><ul class="grammar-list">{items}</ul></div>'
        )
    limits = [
        (
            "Longest reply",
            f"{Config.max_command_bytes:,} bytes",
        ),
        ("Longest message", f"{MAX_EVENT_BYTES:,} bytes"),
        ("Most canvases", f"{MAX_CANVASES}"),
        ("Pen size", "@1 to @10000"),
        ("Longest wait", f"{cmd_mod.MAX_WAIT_SECONDS / 3600:.0f} hours"),
        (
            "Speed presets",
            " / ".join(f"{int(v)}" for v in SPEED_PRESETS.values()) + " pt/s",
        ),
    ]
    limits_html = "".join(
        f"<div><dt>{html.escape(k)}</dt><dd>{html.escape(v)}</dd></div>"
        for k, v in limits
    )
    language = f"""
<section class="section" id="language" data-depth="18" aria-labelledby="language-title">
  <div class="container">
    <div class="section-head">
      <div>{depth_tag(18, "Command language")}<h2 id="language-title">{two_lines("One command|per line.")}</h2></div>
      <p>{marked("The model answers in lines such as “click 92,60”, and Scubadive runs them in order. If one line has a mistake, [none of them runs.] In a live run it takes one line at a time.")}</p>
    </div>
    <div class="lang-grid">
      <div>
        <dl class="limits">{limits_html}</dl>
        <p class="grammar-note">Add <code>--vision</code> to let the model see your screen, and <code>--live</code> to let it click and type.</p>
      </div>
      <div>
        <div class="grammar-tabs" role="tablist" aria-label="Command groups">{"".join(grammar_tabs)}</div>
        {"".join(grammar_panels)}
      </div>
    </div>
  </div>
</section>
"""

    link = f"""
<section class="section" id="link" data-depth="21" aria-labelledby="link-title">
  <div class="container">
    <div class="section-head">
      <div>{depth_tag(21, "Scubadive Link / Blood")}<h2 id="link-title">{two_lines("Ask the other|computer.")}</h2></div>
      <p>Draft up to eight steps on a Mac. The person at the other Mac or Windows PC can decline each action. Link sends the named action, not a picture of the desktop.</p>
    </div>
    <div class="link-comparison">
      <div>
        <h3>What would Link send?</h3>
        <p class="grammar-note">Open a recorded example. Nothing on this page connects to a computer.</p>
        <details open>
          <summary>Open Calculator <span>Mac</span></summary>
          <p>An exact action can go into the plan. It still needs review here and approval there.</p>
          <pre><code>LINK/1 Open Calculator</code></pre>
        </details>
        <details>
          <summary>my downloads <span>Windows</span></summary>
          <p>Link suggests File Explorer. Choosing the suggestion changes the draft. Add it to the plan to see the request below. It won’t open a particular folder.</p>
          <pre><code>LINK/1 Open File Explorer</code></pre>
        </details>
        <details>
          <summary>Do not open Notepad <span>Windows</span></summary>
          <p>Link recognizes the negative instruction. It offers no action and produces no request.</p>
          <pre><code>status=refused   reason=negated</code></pre>
        </details>
      </div>
      <div>
        <h3>Time to choose an action</h3>
        <table>
          <caption>Median nanoseconds per draft on one Mac</caption>
          <thead><tr><th scope="col">Routing mode</th><th scope="col">Rust</th><th scope="col">Blood</th></tr></thead>
          <tbody>
            <tr><th scope="row">Mac, direct</th><td>334</td><td>209</td></tr>
            <tr><th scope="row">Mac, other</th><td>958</td><td>958</td></tr>
            <tr><th scope="row">Windows, direct</th><td>125</td><td>250</td></tr>
            <tr><th scope="row">Windows, other</th><td>416</td><td>459</td></tr>
          </tbody>
        </table>
        <p>Both routers agreed on 724 drafts in each mode. Blood took longer in both Windows cases. “Other” includes suggestions and refusals.</p>
        <p class="grammar-note">This times local decisions, not SSH, approval or app launch. The Windows build passed offline checks. Live desktop actions still need testing.</p>
        <a class="link-guide" href="{BLOB_URL}blood/README.md">Build Link and repeat the comparison</a>
      </div>
    </div>
  </div>
</section>
"""

    # Inside section
    longest = max((m["lines"] for m in modules), default=1) or 1
    module_rows = "".join(
        f'<tr role="row"><td role="cell"><span>{html.escape(m["path"]).replace("/", "/<wbr>")}</span></td><td role="cell"><span>{html.escape(m["role"])}</span></td>'
        f'<td role="cell"><span class="lines"><i style="--w:{round(100 * m["lines"] / longest)}%"></i><b>{m["lines"]}</b></span></td></tr>'
        for m in modules
    )
    inside = f"""
<section class="section" id="inside" data-depth="25" aria-labelledby="inside-title">
  <div class="snow" aria-hidden="true"><i></i><i></i><i></i></div>
  <div class="container">
    <div class="section-head">
      <div>{depth_tag(25, "Session loop")}<h2 id="inside-title">{two_lines("How one click|happens.")}</h2></div>
      <p>A vision model reads the screen and writes a command. Scubadive turns it into mouse and keyboard input, so it works in apps that have no API.</p>
    </div>
    <figure class="loop-figure">
      <ol>
        <li><strong>Ask</strong><span>Describe the task. With <code>--vision</code>, the model also <mark class="sc-mark">gets a screenshot.</mark></span><q>{html.escape(trace["prompt"].split(" and ")[0])}.</q></li>
        <li><strong>Plan</strong><span>The model <mark class="sc-mark">proposes a command,</mark> such as opening the File menu.</span><samp>{html.escape(trace["steps"][1]["actions"][0]["command"])}</samp></li>
        <li><strong>Review</strong><span>In <code>run --live</code>, <mark class="sc-mark">you approve it</mark> in your terminal before Scubadive sends it.</span><samp>Dispatch it? [y/N] y</samp></li>
        <li><strong>Check</strong><span><mark class="sc-mark">Look for the result</mark> in the app. For a saved report, check the destination folder.</span><samp>{html.escape(trace["steps"][-1]["files"][0])}</samp></li>
      </ol>
    </figure>
    <div class="loop-notes">
      <p>The walkthrough uses a simulated folder and doesn’t access your files.</p>
      <p>A test on Linux fills in a real form, presses Submit and checks what arrived. The other systems have no such test yet. <a href="{BLOB_URL}tools/smoke_x11.py">Read the test</a></p>
      <p>The Python package has {pkg_lines:,} lines in {len(modules)} files. Scubadive Link is a separate native app.</p>
    </div>
    <div class="table-scroll">
      <table class="module-table" role="table">
        <thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader"><span>Module</span></th><th scope="col" role="columnheader"><span>Role</span></th><th scope="col" role="columnheader"><span>Lines</span></th></tr></thead>
        <tbody role="rowgroup">{module_rows}</tbody>
      </table>
    </div>
  </div>
</section>
"""

    # Evidence section
    identity_rows = [
        ("Original app", "Skydive.app inside ChatGPT.app/Contents/Resources"),
        ("Bundle ID", "com.openai.sky.dive"),
        ("Version", "26.1214.1002552 (build 1002552)"),
        ("Program file", "18.3 MB, arm64, Swift + AppKit/SwiftUI/Metal"),
        ("SHA-256", "1d88c39b3933e46e785f795099e91bcd0ac0dd39a18489d3a60d681844266493"),
        ("App group", "2DC432GLL2.com.openai.sky.Skydive"),
        (
            "Saved tasks",
            "~/Library/Application Support/com.openai.sky.dive/Tasks/<account-hash>/primary.sqlite3",
        ),
    ]
    identity_html = "".join(
        f"<div><dt>{html.escape(k)}</dt><dd>{html.escape(v)}</dd></div>"
        for k, v in identity_rows
    )
    adapters = ("macos", "linux", "wsl", "windows")
    adapter_count = sum(
        (ROOT / "scubadive/platforms" / f"{name}.py").exists() for name in adapters
    )
    figures = "".join(
        [
            figure(str(tests), "tests"),
            figure(f"{pkg_lines:,}", "lines of Python"),
            figure("0", "other packages to install for a simulated run"),
            figure(str(adapter_count), "OS adapters: macOS, Linux, WSL and Windows"),
        ]
    )
    evidence = f"""
<section class="section" id="evidence" data-depth="32" aria-labelledby="evidence-title">
  <div class="snow" aria-hidden="true"><i></i><i></i><i></i></div>
  <div class="container">
    <div class="section-head">
      <div>{depth_tag(32, "Evidence")}<h2 id="evidence-title">{two_lines("Based on|a Mac app.")}</h2></div>
      <p>{marked("The ChatGPT app for the Mac has another app inside. It is called Skydive, and it clicks and types for the model. Scubadive speaks the same command language, but it is new Python code with [none of Skydive’s code] in it.")}</p>
    </div>
    <div class="evidence-grid">
      <div>
        <dl class="identity-ledger">{identity_html}</dl>
        <div class="evidence-link"><a class="btn" href="findings.html">Read the findings</a></div>
      </div>
      <div>
        <div class="evidence-figures">{figures}</div>
        <p class="evidence-meta">The findings come from {evidence_count} files of evidence ({html.escape(evidence_size)}). The tests are {test_lines:,} lines.</p>
      </div>
    </div>
  </div>
</section>
"""

    clone_cmd = f"git clone {REPO_URL}.git\ncd scubadive"
    actions = [action for step in trace["steps"] for action in step["actions"]]
    commands = r"\n".join(action["command"] for action in actions)
    exec_cmd = f"python3 -m scubadive exec --platform memory '{commands}'"
    outcomes = "".join(
        f"<li><code>{html.escape(step['command'])}</code>"
        f"<code>{step['receipt']['effect']} {step['receipt']['evidence']}</code></li>"
        for step in actions
    )
    run = f"""
<section class="section" id="run" data-depth="10" aria-labelledby="run-title">
  <div class="thermocline" aria-hidden="true">{"<i></i>" * 7}</div>
  <div class="container">
    <div class="section-head">
      <div>{depth_tag(10, "First dive")}<h2 id="run-title">{two_lines("Run it|yourself.")}</h2></div>
      <p>Try the export commands with Python {html.escape(python_req)} or newer. This first run needs no model or desktop permissions. <mark class="sc-mark">Input is simulated,</mark> so it won’t create a PDF.</p>
    </div>
    <div class="run-grid">
      <ol class="run-index">
        <li><span class="step-num">1</span><a class="step-text" href="#checkout"><span>Get the source</span></a></li>
        <li><span class="step-num">2</span><a class="step-text" href="#execute"><span>Simulate the export</span></a></li>
        <li><span class="step-num">3</span><a class="step-text" href="#compare"><span>Check the result</span></a></li>
      </ol>
      <div class="run-steps">
        <div class="run-step" id="checkout">
          <h3>Get the source</h3>
          <div class="code-slab"><pre id="cmd-clone"><code>{html.escape(clone_cmd).replace("scubamount/", "scubamount/<wbr>")}</code></pre><button class="copy-btn" type="button" data-copy="cmd-clone">Copy</button></div>
        </div>
        <div class="run-step" id="execute">
          <h3>Simulate the export</h3>
          <p>These are the commands from the walkthrough. Each <code>\\n</code> starts a new line. Nothing on your screen moves.</p>
          <div class="code-slab"><pre id="cmd-exec"><code>{html.escape(exec_cmd)}</code></pre><button class="copy-btn" type="button" data-copy="cmd-exec">Copy</button></div>
        </div>
        <div class="run-step" id="compare">
          <h3>Check the result</h3>
          <p>Each line ends with <code>dispatched</code> and <code>simulated</code>. That means it worked, and your own mouse did nothing.</p>
          <ol class="outcomes">{outcomes}</ol>
          <p>Next, <a href="wiki/models.html">connect a model</a>. Use a local endpoint to keep screenshots on your machine. Add <code>--vision</code> to show it your screen and <code>--live</code> to let it click.</p>
          <p>For a warm vision session on macOS 14 or later, install the <code>macos</code> extra with <code>python3 -m pip install '.[macos]'</code> and keep <code>scubadive run --vision</code> open. Otherwise the Mac takes each picture with <code>screencapture</code>.</p>
          <p>On one Mac with our own test panel, a warm look took 34 ms, a reviewed click 31 ms and the whole look, click and read-back loop 108 ms. These are separate medians of seven runs with local text recognition, not a full display or model response.</p>
          <a href="wiki/reference-cli.html">CLI reference</a>
        </div>
      </div>
    </div>
  </div>
</section>
"""

    # Wiki section
    def wiki_group(title: str, pages: list[str]) -> str:
        items = []
        for page in pages:
            desc = page_summary(descriptions.get(page, ""))
            items.append(
                f'<li><a href="wiki/{page[:-3]}.html"><span class="page-name">{html.escape(page_label(page))}</span><span class="page-desc">{html.escape(desc)}</span></a></li>'
            )
        return f'<div class="wiki-group"><h3><span>{html.escape(title)}</span></h3><ul>{"".join(items)}</ul></div>'

    wiki = f"""
<section class="section sc-stop" id="wiki" data-depth="40" aria-labelledby="wiki-title">
  <div class="snow" aria-hidden="true"><i></i><i></i><i></i></div>
  <div class="container">
    <div class="section-head">
      <div>{depth_tag(40, "Logbook")}<h2 id="wiki-title">{two_lines("Read the|wiki.")}</h2></div>
      <p>The guides are edited by hand. A script makes the reference pages from the source, and a check on every push makes sure <mark class="sc-mark">they match the code.</mark></p>
    </div>
    <div class="wiki-grid">
      {wiki_group("Guides", WIKI_GROUPS[0][1])}
      {wiki_group("Topics", WIKI_GROUPS[1][1])}
      {wiki_group("Reference", WIKI_GROUPS[2][1])}
    </div>
  </div>{project_signs()}
</section>
</main>
"""
    body = (
        hero
        + build_walkthrough(trace)
        + run
        + language
        + link
        + inside
        + evidence
        + wiki
    )
    return page_shell(
        title="Scubadive: Give your AI a desktop.",
        description="Scubadive lets an AI model see your screen and use your mouse and keyboard. It is open source, runs on Python and works with local models.",
        body=body,
        out_rel="index.html",
        body_class="home",
    )


# Build orchestration


def build_assets() -> dict[str, bytes]:
    """Check the finished assets in place and derive the cache-keyed preview."""
    files = {}
    header = ROOT / "docs" / "brand" / "scubadive.png"
    checksums = {
        header.relative_to(ROOT).as_posix(): hashlib.sha256(
            header.read_bytes()
        ).hexdigest()
    }
    for path in PACKED.rglob("*"):
        if path.is_file() and path != DIST / OG_IMAGE:
            data = path.read_bytes()
            checksums[path.relative_to(ROOT).as_posix()] = hashlib.sha256(
                data
            ).hexdigest()
            files[path.relative_to(DIST).as_posix()] = data

    expected = {}
    for line in (SITE / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        expected[name] = digest
    if checksums != expected:
        changed = sorted(
            name
            for name in checksums.keys() | expected.keys()
            if checksums.get(name) != expected.get(name)
        )
        raise ValueError(
            "Finished assets differ from site/SHA256SUMS: " + ", ".join(changed)
        )
    files[OG_IMAGE] = files["assets/og-card.png"]
    return files


def build_site_outputs() -> dict[str, bytes]:
    manifest = json.loads((WIKI / "manifest.json").read_text(encoding="utf-8"))
    manifest_pages = manifest["pages"]
    manifest_set = {p["path"] for p in manifest_pages}
    descriptions = {p["path"]: p["description"] for p in manifest_pages}
    modules, pkg_lines, test_lines = module_inventory()
    tests = count_test_functions()
    evidence_count, evidence_size = evidence_facts()
    bench = build_bench()

    outputs: dict[str, bytes] = {}
    outputs.update(build_assets())

    index_html = build_index(
        modules=modules,
        pkg_lines=pkg_lines,
        test_lines=test_lines,
        tests=tests,
        evidence_count=evidence_count,
        evidence_size=evidence_size,
        bench=bench,
        manifest_pages=manifest_pages,
    )
    outputs["index.html"] = index_html.encode("utf-8")

    resolver = LinkResolver(manifest_set)

    # Wiki pages
    for page in [p["path"] for p in manifest_pages]:
        src_rel = f"llm-wiki/{page}"
        out_rel = f"wiki/{page[:-3]}.html"
        text = (ROOT / src_rel).read_text(encoding="utf-8")
        rendered, toc = render_markdown(text, src_rel, out_rel, resolver, manifest_set)
        title_line = next(
            (ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")),
            page[:-3],
        )
        body = f"""
<div class="container wiki-layout">
  {sidebar_html(out_rel, descriptions)}
  <article class="wiki-article">
    <p class="wiki-back"><a href="../index.html#wiki">Back to the wiki index</a></p>
    {rendered}
  </article>
</div>"""
        html_doc = page_shell(
            title=f"{re.sub(r'[*`]', '', title_line)} | Scubadive wiki",
            description=descriptions.get(page, "Scubadive LLM wiki page"),
            body=f'<main id="main">{body}</main>',
            out_rel=out_rel,
        )
        outputs[out_rel] = html_doc.encode("utf-8")

    # Repo docs
    for out_rel, src_rel, label in DOC_PAGES:
        text = (ROOT / src_rel).read_text(encoding="utf-8")
        rendered, _ = render_markdown(text, src_rel, out_rel, resolver, manifest_set)
        title_line = next(
            (ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), label
        )
        back_href = posixpath.relpath("index.html", posixpath.dirname(out_rel) or ".")
        body = f"""
<div class="container wiki-layout">
  {sidebar_html(out_rel, descriptions)}
  <article class="wiki-article">
    <p class="wiki-back"><a href="{back_href}">Back to the home page</a></p>
    {rendered}
  </article>
</div>"""
        html_doc = page_shell(
            title=f"{re.sub(r'[*`]', '', title_line)} | Scubadive",
            description=label,
            body=f'<main id="main">{body}</main>',
            out_rel=out_rel,
        )
        outputs[out_rel] = html_doc.encode("utf-8")

    return outputs


def first_difference(rel: str, target: Path, data: bytes) -> str:
    """Name the first line that differs, so a CI failure on another OS shows why."""
    if not target.exists():
        return f"{rel}: missing"
    old = target.read_bytes().decode("utf-8", "replace").splitlines()
    new = data.decode("utf-8", "replace").splitlines()
    for i, (a, b) in enumerate(zip(old, new), 1):
        if a != b:
            col = next(
                (j for j, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b))
            )
            lo = max(0, col - 120)
            return (
                f"{rel}:{i}:{col}:\n  committed: ...{a[lo : col + 180]}\n"
                f"  generated: ...{b[lo : col + 180]}"
            )
    return f"{rel}: line count {len(old)} committed, {len(new)} generated"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    outputs = build_site_outputs()
    changed: list[str] = []
    for rel, data in sorted(outputs.items()):
        if rel.startswith("assets/") and rel != OG_IMAGE:
            continue  # Already checked against SHA256SUMS.
        target = DIST / rel
        existing = target.read_bytes() if target.exists() else None
        if existing != data:
            changed.append(rel)
            if not args.check:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)

    if args.check:
        if changed:
            print(
                "site out of date; rebuild with tools/build_site.py:",
                ", ".join(changed),
                file=sys.stderr,
            )
            for rel in changed[:3]:
                print(first_difference(rel, DIST / rel, outputs[rel]), file=sys.stderr)
            return 1
        print(f"site up to date ({len(outputs)} files)")
        return 0
    print(
        f"wrote {len(changed)} updated file(s) into site/dist ({len(outputs)} total files)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
