"""Regressions replayed from real runs on Windows 11, KDE Plasma Wayland and X11.

Each test reproduces a failure seen live (a model reply, platform output or a
tool error) and checks that current main handles it. Reported by KeyArgo.
"""

import base64
import json
import subprocess
import sys

import pytest

from scubadive import Config, Session
from scubadive.commands import parse_command, parse_reply
from scubadive.config import ModelSpec
from scubadive.executor import DesktopExecutor
from scubadive.geometry import Picture
from scubadive.models import ChatMessage, CommandModel, OpenAICompatibleModel
from scubadive.platforms import linux as linux_mod
from scubadive.platforms import wsl as wsl_mod
from scubadive.prompts import build_system_prompt


def _png(width: int, height: int) -> bytes:
    import struct
    import zlib

    raw = b"".join(b"\x00" + b"\x00" * (width * 3) for _ in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


class RecordingModel:
    def __init__(self, replies):
        self.replies = list(replies)
        self.spec = ModelSpec(id="recording", provider="script")
        self.calls = []

    def complete(self, messages, **kwargs):
        self.calls.append(list(messages))
        return self.replies.pop(0) if self.replies else ""


def _session(replies, **config):
    model = RecordingModel(replies)
    return Session(model, config=Config(**config)), model


# Command language


def test_text_with_apostrophe_is_typed():
    # Live run: "text it's done" was rejected as invalid quoting.
    session, _ = _session(["text it's done"])
    results = session.send("type it", max_steps=1)
    assert [r.ok for r in results] == [True]
    assert ("type_text", "it's done") in session.platform.events


@pytest.mark.parametrize("line,text", [
    ("text don't stop", "don't stop"),
    ('type say "hi"', 'say "hi"'),
    ("label 10,10 : it's here", "it's here"),
    ("text1 10,10:it's ink", "it's ink"),
])
def test_apostrophes_and_quotes_in_free_text(line, text):
    cmd = parse_command(line)
    assert text in (cmd.text, cmd.label_text, cmd.ink_text)


def test_garbled_reply_is_retried_with_a_useful_message():
    # Windows run 2: tool-call syntax glued onto a click.
    session, model = _session([
        'click left single 845,465call:desktop:click{button:"left",clicks:1,x:845,y:465}',
        "click left single 845,465",
    ])
    results = session.send("open notepad", max_steps=3)
    assert [r.ok for r in results] == [True]
    retry = model.calls[1][-1].content
    assert "845,465call" in retry and "one per line" in retry


def test_bracketed_usage_syntax_is_retried():
    session, _ = _session(["click left [single] [960,540]", "click left single 960,540"])
    results = session.send("click the middle of the screen", max_steps=2)
    assert [r.command.raw for r in results if r.ok] == ["click left single 960,540"]


def test_task_stays_in_view_on_a_long_run():
    task = "Open Notepad and type exactly: hello from dive"
    session, model = _session(["move 1,1"] * 10, history_turns=2)
    session.send(task, max_steps=10)
    assert len(model.calls) == 10
    assert all(task in (m[-1].content or "") for m in model.calls)


def test_model_is_told_which_command_failed():
    session, model = _session(["click 99999,99999", "move 1,1"])
    session.send("go", max_steps=2)
    assert "Absolute mouse coordinates" in model.calls[1][-1].content


# Prompts


def test_mac_prompt_is_unchanged():
    assert build_system_prompt(platform_name="macos") == build_system_prompt()
    assert "command+c" in build_system_prompt()


@pytest.mark.parametrize("name", ["linux", "windows", "wsl"])
def test_prompt_off_mac_uses_ctrl_and_no_spotlight(name):
    prompt = build_system_prompt(platform_name=name)
    assert "ctrl+c" in prompt
    assert "command+" not in prompt and "spotlight" not in prompt
    assert "confirm MILLISECONDS" not in prompt


def test_session_prompt_follows_the_platform():
    session, model = _session(["move 1,1"])
    session.source.name = "linux"
    session.send("go")
    assert "ctrl+c" in model.calls[0][0].content


# Models


def test_timeout_does_not_leak_into_the_request_body(monkeypatch):
    sent = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": "move 1,1"}}]}).encode()

    def fake_urlopen(req, timeout):
        sent["body"] = json.loads(req.data)
        sent["timeout"] = timeout
        return Response()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    spec = ModelSpec(id="m", provider="openai-compatible", base_url="http://127.0.0.1:9",
                     extra={"timeout": 7})
    OpenAICompatibleModel(spec).complete([ChatMessage(role="user", content="hi")])
    assert "timeout" not in sent["body"] and sent["timeout"] == 7


def test_command_model_gets_the_newest_screenshot(tmp_path):
    script = tmp_path / "model.py"
    script.write_text(
        "import json, os, sys\n"
        "p = json.load(sys.stdin)\n"
        "data = open(p['image_path'], 'rb').read()\n"
        "print(p['image_path'] == os.environ['SCUBADIVE_IMAGE'], data.decode())\n"
    )
    old = base64.b64encode(b"old").decode()
    new = base64.b64encode(b"new").decode()
    spec = ModelSpec(id="cli", provider="command", command=[sys.executable, str(script)])
    reply = CommandModel(spec).complete([
        ChatMessage(role="user", content="a", image=old),
        ChatMessage(role="user", content="b", image=new),
    ])
    assert reply.split() == ["True", "new"]


def test_command_model_without_image_has_no_path(tmp_path):
    script = tmp_path / "model.py"
    script.write_text(
        "import json, os, sys\n"
        "p = json.load(sys.stdin)\n"
        "print(p['image_path'], 'SCUBADIVE_IMAGE' in os.environ)\n"
    )
    spec = ModelSpec(id="cli", provider="command", command=[sys.executable, str(script)])
    reply = CommandModel(spec).complete([ChatMessage(role="user", content="a")])
    assert reply.split() == ["None", "False"]


# Linux


class FakeTools:
    """Record Linux helper calls and answer like the real tools."""

    def __init__(self, monkeypatch, tools, env, outputs=None):
        self.calls = []
        self.outputs = outputs or {}
        for key in ("WAYLAND_DISPLAY", "DISPLAY", "XDG_SESSION_TYPE", "XDG_CURRENT_DESKTOP",
                    "HYPRLAND_INSTANCE_SIGNATURE"):
            monkeypatch.delenv(key, raising=False)
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        monkeypatch.setattr(linux_mod.shutil, "which",
                            lambda n: f"/usr/bin/{n}" if n in tools else None)
        monkeypatch.setattr(linux_mod.subprocess, "run", self.run)

    def run(self, args, **kwargs):
        self.calls.append(list(args))
        out = self.outputs.get(args[0], b"")
        if callable(out):
            return out(args, kwargs)
        if isinstance(out, tuple):
            return subprocess.CompletedProcess(args, out[0], out[1], out[2])
        return subprocess.CompletedProcess(args, 0, out, b"")


KDE = {"WAYLAND_DISPLAY": "wayland-0", "XDG_SESSION_TYPE": "wayland", "XDG_CURRENT_DESKTOP": "KDE",
       "DISPLAY": ":0"}
XRANDR = (b"Screen 0: minimum 16 x 16, current 1920 x 1080, maximum 32767 x 32767\n"
          b"XWAYLAND0 connected primary 1920x1080+0+0 (normal) 600mm x 340mm\n")


def _spectacle(args, kwargs):
    path = args[args.index("-o") + 1]
    with open(path, "wb") as fh:
        fh.write(_png(1920, 1080))
    return subprocess.CompletedProcess(args, 0, b"", b"")


def test_kde_wayland_screenshot_uses_spectacle(monkeypatch):
    # KDE Plasma Wayland: grim is wlroots-only and import returns nothing.
    fake = FakeTools(monkeypatch, {"spectacle", "ydotool", "xrandr", "import"}, KDE,
                     {"spectacle": _spectacle, "xrandr": XRANDR})
    platform = linux_mod.LinuxPlatform()
    assert platform.capabilities.screenshots
    shot = platform.screenshot()
    assert shot.source == "spectacle" and shot.picture == Picture(1920, 1080)
    assert not any(c[0] in ("hyprctl", "grim", "import") for c in fake.calls)


def test_gnome_wayland_screenshot_uses_gnome_screenshot(monkeypatch):
    def gnome(args, kwargs):
        with open(args[args.index("-f") + 1], "wb") as fh:
            fh.write(_png(1920, 1080))
        return subprocess.CompletedProcess(args, 0, b"", b"")

    env = {**KDE, "XDG_CURRENT_DESKTOP": "ubuntu:GNOME"}
    FakeTools(monkeypatch, {"gnome-screenshot", "ydotool", "xrandr"}, env,
              {"gnome-screenshot": gnome, "xrandr": XRANDR})
    assert linux_mod.LinuxPlatform().screenshot().source == "gnome-screenshot"


def test_kde_wayland_input_uses_ydotool_not_hyprctl(monkeypatch):
    fake = FakeTools(monkeypatch, {"ydotool", "xrandr"}, KDE, {"xrandr": XRANDR})
    platform = linux_mod.LinuxPlatform()
    executor = DesktopExecutor(platform)
    pic = platform.picture()
    commands, error = parse_reply("click double 100,200\nscroll 120\ntext Hello, it's me\npress alt+space", pic)
    assert error is None
    results = executor.execute_reply(commands, pic)
    assert all(r.ok for r in results), [r.error for r in results]
    tools = [c[0] for c in fake.calls if c[0] != "xrandr"]
    assert set(tools) == {"ydotool"}, fake.calls
    sent = [c[1:] for c in fake.calls if c[0] == "ydotool"]
    assert ["mousemove", "--absolute", "-x", "100", "-y", "200"] in sent
    assert ["click", "--repeat", "2", "--next-delay", "60", "0xC0"] in sent
    assert ["mousemove", "--wheel", "-x", "0", "-y", "2"] in sent
    # Literal text from stdin: no backslash escapes, nothing typed in argv.
    assert ["type", "--file", "-"] in sent and not any("Hello" in a for c in sent for a in c)
    assert platform.pointer().x == 100


def test_hyprland_keeps_hyprctl(monkeypatch):
    env = {"WAYLAND_DISPLAY": "wayland-1", "XDG_SESSION_TYPE": "wayland",
           "XDG_CURRENT_DESKTOP": "Hyprland", "HYPRLAND_INSTANCE_SIGNATURE": "x"}
    monitors = json.dumps([{"name": "DP-1", "x": 0, "y": 0, "width": 2560, "height": 1440,
                            "scale": 1, "transform": 0}]).encode()
    fake = FakeTools(monkeypatch, {"hyprctl", "grim", "ydotool", "wtype"}, env,
                     {"hyprctl": lambda a, k: subprocess.CompletedProcess(
                         a, 0, b"ok" if "dispatch" in a else monitors, b"")})
    platform = linux_mod.LinuxPlatform()
    platform.move_to(5, 5)
    platform.type_text("hi")
    assert ["hyprctl", "dispatch", "movecursor", "5", "5"] in fake.calls
    assert any(c[0] == "wtype" for c in fake.calls)


def test_kde_region_capture_crops_in_device_pixels(monkeypatch):
    # A 2x HiDPI desktop: spectacle returns 3840x2160 for a 1920x1080 picture.
    def hidpi(args, kwargs):
        with open(args[args.index("-o") + 1], "wb") as fh:
            fh.write(_png(3840, 2160))
        return subprocess.CompletedProcess(args, 0, b"", b"")

    fake = FakeTools(monkeypatch, {"spectacle", "ydotool", "xrandr", "magick"}, KDE, {
        "spectacle": hidpi, "xrandr": XRANDR,
        "magick": lambda a, k: subprocess.CompletedProcess(a, 0, _png(200, 100), b""),
    })
    shot = linux_mod.LinuxPlatform().screenshot_region((10, 20, 100, 50))
    assert shot.picture == Picture(100, 50)
    assert ["magick", "png:-", "-crop", "200x100+20+40", "+repage", "png:-"] in fake.calls


def test_kde_pointer_is_unknown_until_placed(monkeypatch):
    # ydotool cannot read the pointer; a guessed (0,0) would misplace relative
    # moves and plain clicks, so they are refused until an absolute move.
    FakeTools(monkeypatch, {"ydotool", "xrandr"}, KDE, {"xrandr": XRANDR})
    platform = linux_mod.LinuxPlatform()
    executor = DesktopExecutor(platform)
    pic = platform.picture()
    first = executor.execute_reply([parse_command("move +10,+10")], pic)[0]
    assert not first.ok and "unknown" in first.error
    placed = executor.execute_reply([parse_command("move 50,60"), parse_command("move +10,+10")], pic)
    assert [r.ok for r in placed] == [True, True] and platform.pointer().x == 60


def test_live_review_on_kde_requires_explicit_coordinates(monkeypatch):
    FakeTools(monkeypatch, {"ydotool", "xrandr"}, KDE, {"xrandr": XRANDR})
    model = RecordingModel(["click", "click 10,10"])
    session = Session(model, platform=linux_mod.LinuxPlatform(), live=True, review=lambda raw: True)
    first = session.send("go")
    assert not first[0].ok and "self-contained" in first[0].error
    assert session.send("go")[0].ok


def test_ydotool_type_reads_stdin_without_escapes(monkeypatch):
    sent = {}

    def capture(args, kwargs):
        sent["args"], sent["input"] = list(args), kwargs.get("input")
        return subprocess.CompletedProcess(args, 0, b"", b"")

    FakeTools(monkeypatch, {"ydotool", "xrandr"}, KDE, {"xrandr": XRANDR, "ydotool": capture})
    linux_mod.LinuxPlatform().type_text(r"rm -rf x\n")
    assert sent["args"] == ["ydotool", "type", "--file", "-"]
    assert sent["input"] == rb"rm -rf x\n"


def test_quoted_text1_still_parses_as_before():
    assert parse_command('text1 "10,10:two words"').ink_text == "two words"
    assert parse_command('text1 10,10:"two words"').ink_text == "two words"


def test_missing_ydotoold_names_the_daemon(monkeypatch):
    # ydotool installed, daemon not running: clicks did nothing yet reported ok.
    FakeTools(monkeypatch, {"ydotool", "xrandr"}, KDE, {
        "xrandr": XRANDR,
        "ydotool": (0, b"", b"failed to connect socket `/tmp/.ydotool_socket': No such file"),
    })
    platform = linux_mod.LinuxPlatform()
    result = DesktopExecutor(platform).execute_reply([parse_command("click 10,10")], platform.picture())[0]
    assert not result.ok and "ydotoold" in result.error


def test_x11_double_click_is_one_call(monkeypatch):
    fake = FakeTools(monkeypatch, {"xdotool", "xrandr"}, {"DISPLAY": ":0", "XDG_SESSION_TYPE": "x11"},
                     {"xrandr": XRANDR})
    linux_mod.LinuxPlatform().click("left", 2)
    assert fake.calls == [["xdotool", "click", "--repeat", "2", "--delay", "60", "1"]]


# Release surface


def test_version_flag_matches_package(capsys):
    from scubadive import __version__
    from scubadive.cli import main

    with pytest.raises(SystemExit) as done:
        main(["--version"])
    assert done.value.code == 0 and capsys.readouterr().out.strip() == f"scubadive {__version__}"


def test_doctor_is_read_only_and_names_fixes(monkeypatch, capsys):
    from scubadive import doctor

    monkeypatch.setattr(doctor, "detect_platform", lambda: "linux")
    monkeypatch.setattr(doctor.shutil, "which", lambda n: None)
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: pytest.fail("doctor ran a process"))
    for key in ("XDG_SESSION_TYPE", "HYPRLAND_INSTANCE_SIGNATURE"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")
    assert doctor.run(as_json=True) == 1
    report = json.loads(capsys.readouterr().out)
    names = {c["name"]: c for c in report["checks"]}
    assert "capture (spectacle)" in names and not names["input (ydotool)"]["ok"]
    assert all(c["fix"] for c in report["checks"] if not c["ok"])


def test_doctor_on_memory_is_ready(monkeypatch, capsys):
    from scubadive import doctor

    monkeypatch.setattr(doctor, "detect_platform", lambda: "memory")
    assert doctor.run() == 0
    assert "ready" in capsys.readouterr().out


# Windows


def test_windows_typing_is_one_call_and_paced(monkeypatch):
    calls = []
    platform = wsl_mod.WSLPlatform(dry_run=True)
    monkeypatch.setattr(platform, "_run_ps", lambda s, text=None, timeout=15: calls.append((s, text)) or b"")
    text = "Hello from Dive! It's 1, 2, 3."
    platform.type_text(text)
    assert len(calls) == 1 and calls[0][1] == text
    assert "Thread.Sleep" in wsl_mod._INPUT


def test_windows_double_click_is_one_call(monkeypatch):
    calls = []
    platform = wsl_mod.WSLPlatform(dry_run=True)
    monkeypatch.setattr(platform, "_run_ps", lambda s, text=None, timeout=15: calls.append(s) or b"")
    platform.click("left", 2)
    assert len(calls) == 1 and "$i -lt 2" in calls[0]
