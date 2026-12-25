"""Linux input and capture for X11 and for Hyprland, KDE and GNOME on Wayland."""

from __future__ import annotations

import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from .base import DisplayInfo, PlatformCapabilities, PointerState, Screenshot, capture_rect, checked_png
from ..geometry import Picture

KEY_CODES_YDOTOOL = {
    "j": 36,
    "k": 37,
    "l": 38,
    "n": 49,
    "m": 50,
    "u": 22,
    "i": 23,
    "o": 24,
    "p": 25,
    "a": 30,
    "s": 31,
    "d": 32,
    "f": 33,
    "h": 35,
    "g": 34,
    "z": 44,
    "x": 45,
    "c": 46,
    "v": 47,
    "b": 48,
    "q": 16,
    "w": 17,
    "e": 18,
    "r": 19,
    "y": 21,
    "t": 20,
    "1": 2,
    "2": 3,
    "3": 4,
    "4": 5,
    "5": 6,
    "6": 7,
    "7": 8,
    "8": 9,
    "9": 10,
    "0": 11,
    "minus": 12,
    "equal": 13,
    "backspace": 14,
    "tab": 15,
    "left_bracket": 26,
    "right_bracket": 27,
    "enter": 28,
    "return": 28,
    "ctrl": 29,
    "control": 29,
    "semicolon": 39,
    "apostrophe": 40,
    "grave": 41,
    "shift": 42,
    "backslash": 43,
    "comma": 51,
    "period": 52,
    "slash": 53,
    "option": 56,
    "command": 125,
    "space": 57,
    "escape": 1,
    "up": 103,
    "down": 108,
    "left": 105,
    "right": 106,
    "home": 102,
    "pageup": 104,
    "pagedown": 109,
    "delete": 111,
    "end": 107,
    "insert": 110,
    "capslock": 58,
    "super": 125,
    "cmd": 125,
    "alt": 56,
    "right_cmd": 126,
    "right_command": 126,
    "right_ctrl": 97,
    "right_option": 100,
    "left_option": 56,
    "left_shift": 42,
    "right_shift": 54,
    "f1": 59,
    "f2": 60,
    "f3": 61,
    "f4": 62,
    "f5": 63,
    "f6": 64,
    "f7": 65,
    "f8": 66,
    "f9": 67,
    "f10": 68,
    "f11": 87,
    "f12": 88,
}
X_KEYS = {
    "command": "Super_L", "cmd": "Super_L", "super": "Super_L",
    "right_cmd": "Super_R", "right_command": "Super_R",
    "option": "Alt_L", "alt": "Alt_L", "left_option": "Alt_L", "right_option": "Alt_R",
    "ctrl": "Control_L", "control": "Control_L", "right_ctrl": "Control_R",
    "shift": "Shift_L", "left_shift": "Shift_L", "right_shift": "Shift_R",
    "enter": "Return", "return": "Return", "escape": "Escape", "tab": "Tab",
    "backspace": "BackSpace", "capslock": "Caps_Lock", "delete": "Delete",
    "pageup": "Page_Up", "pagedown": "Page_Down", "insert": "Insert",
    "left_bracket": "bracketleft", "right_bracket": "bracketright",
    **{name: name.title() for name in ("left", "right", "up", "down", "home", "end")},
    **{f"f{i}": f"F{i}" for i in range(1, 13)},
}


def _run(args: list[str], *, timeout: int = 10, **kwargs: Any) -> subprocess.CompletedProcess:
    if not shutil.which(args[0]):
        raise OSError(f"{args[0]} is not installed")
    try:
        result = subprocess.run(args, capture_output="stdout" not in kwargs,
                                check=False, timeout=timeout, **kwargs)
    except subprocess.SubprocessError:
        raise OSError(f"{args[0]} failed or timed out") from None
    err = (result.stderr or b"") if isinstance(result.stderr, bytes) else b""
    if args[0] == "ydotool" and (result.returncode or b"failed to connect socket" in err):
        # ydotool 1.x exits 0 when its daemon is missing, so check stderr too.
        raise OSError("ydotool could not reach ydotoold. Start ydotoold and set YDOTOOL_SOCKET; "
                      "see the README's Linux setup.")
    if result.returncode:
        raise OSError(f"{args[0]} exited with status {result.returncode}")
    return result


def _crop_png(png: bytes, x: int, y: int, w: int, h: int) -> bytes:
    """Crop with ImageMagick; a single-monitor capture never needs it."""
    tool = shutil.which("magick") or shutil.which("convert")
    if not tool:
        raise OSError("Install ImageMagick to capture one monitor or a region on KDE or GNOME")
    out = _run([Path(tool).name, "png:-", "-crop", f"{w}x{h}+{x}+{y}", "+repage", "png:-"],
               input=png, timeout=15).stdout
    return out


def _desktop() -> str:
    """kde, gnome, hyprland or '' for other compositors."""
    current = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") or "hyprland" in current:
        return "hyprland"
    for name in ("kde", "gnome"):
        if name in current:
            return name
    return ""


class LinuxPlatform:
    name = "linux"

    def __init__(self, *, dry_run: bool = False, **_: Any):
        self.dry_run = dry_run
        session = os.environ.get("XDG_SESSION_TYPE", "").lower()
        wayland = bool(os.environ.get("WAYLAND_DISPLAY"))
        self._wayland = session == "wayland" or (session != "x11" and wayland)
        self._connected = wayland if self._wayland else bool(os.environ.get("DISPLAY"))
        # KDE Plasma and GNOME have no hyprctl, grim or wtype; they get geometry
        # from XWayland's xrandr, capture from their own tool and input from ydotool.
        desktop = _desktop() if self._wayland else ""
        self._shell = desktop if desktop in ("kde", "gnome") else ""
        self._input = "ydotool" if self._wayland else "xdotool"
        self._text = "ydotool" if self._shell else "wtype" if self._wayland else "xdotool"
        self._geometry = "hyprctl" if self._wayland and not self._shell else "xrandr"
        if not dry_run and not self._wayland and not shutil.which("xrandr"):
            self._geometry = "xdotool"
        capture = {"kde": "spectacle", "gnome": "gnome-screenshot"}.get(self._shell, "grim")
        self._capture_tool = capture if self._wayland else "import"
        self._events: list[tuple] = []
        self._x = self._y = 0.0
        self._pointer_known = False
        live = not dry_run and self._connected
        self.capabilities = PlatformCapabilities(
            name=self.name, symbolic_hotkeys=False, confirm=False, local_mac=False,
            screenshots=live and bool(shutil.which(self._geometry)) and bool(
                shutil.which(self._capture_tool) if self._wayland
                else shutil.which("import") or shutil.which("scrot")
            ),
            key_names=tuple(KEY_CODES_YDOTOOL) if dry_run or live and shutil.which(self._input) else (),
            can_key_text=dry_run or live and bool(shutil.which(self._text)),
        )

    def _require_session(self) -> None:
        if not self._connected:
            raise OSError("No active Wayland or X11 display")

    def displays(self) -> list[DisplayInfo]:
        if self.dry_run:
            return [DisplayInfo("main", 0, 0, 1920, 1080, True)]
        self._require_session()
        if self._wayland and not self._shell:
            monitors = json.loads(_run(["hyprctl", "-j", "monitors"]).stdout)
            result = []
            try:
                for m in monitors:
                    w, h, scale = m["width"], m["height"], m["scale"]
                    if min(w, h, scale) <= 0:
                        raise ValueError("Invalid monitor geometry")
                    if m.get("transform", 0) % 2:
                        w, h = h, w
                    result.append(DisplayInfo(m["name"], m["x"], m["y"], round(w / scale),
                                              round(h / scale), not result))
            except (KeyError, TypeError) as exc:
                raise OSError("Invalid Hyprland monitor data") from exc
            if not result:
                raise OSError("No active Hyprland monitors")
            return result
        if self._geometry == "xdotool":
            w, h = map(int, _run(["xdotool", "getdisplaygeometry"]).stdout.split())
            return [DisplayInfo("main", 0, 0, w, h, True)]
        query = _run(["xrandr", "--query"]).stdout.decode()
        displays = []
        screen = re.search(r"current (\d+) x (\d+)", query)
        if screen:
            displays.append(DisplayInfo("main", 0, 0, *map(int, screen.groups()), primary=True))
        for name, w, h, x, y in re.findall(
            r"^(\S+) connected(?: primary)? (\d+)x(\d+)([+-]\d+)([+-]\d+)", query, re.MULTILINE
        ):
            displays.append(DisplayInfo(name, int(x), int(y), int(w), int(h), not displays))
        if not displays:
            raise OSError("xrandr returned no active display")
        return displays

    def _display(self, display_id: str = "") -> DisplayInfo:
        displays = self.displays()
        if display_id in ("", "main", "0"):
            return displays[0]
        for display in displays:
            if display.id == display_id:
                return display
        raise ValueError("Unknown display")

    def picture(self, display_id: str = "") -> Picture:
        return self._display(display_id).picture()

    def screenshot(self, display_id: str = "") -> Screenshot:
        display = self._display(display_id)
        return self._capture(display, (0, 0, display.width, display.height))

    def screenshot_region(self, region) -> Screenshot:
        return self._capture(self._display(), region)

    def _capture(self, display: DisplayInfo, region) -> Screenshot:
        if self.dry_run:
            raise OSError("No screenshot available in dry run")
        x, y, w, h = capture_rect(display, region)
        if self._shell:
            return self._capture_shell(display, x, y, w, h)
        if self._wayland:
            tool = "grim"
            png = _run([tool, "-s", "1", "-g", f"{x},{y} {w}x{h}", "-"], timeout=15).stdout
        elif shutil.which("import"):
            tool = "import"
            args = [tool, "-window", "root", "-crop", f"{w}x{h}{x:+}{y:+}", "png:-"]
            png = _run(args, timeout=15).stdout
        else:
            tool = "scrot"
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "capture.png"
                _run([tool, "-a", f"{x},{y},{w},{h}", str(path)], timeout=15)
                png = path.read_bytes()
        return Screenshot(Picture(w, h), checked_png(png, w, h), display.id, tool)

    def _capture_shell(self, display: DisplayInfo, x: int, y: int, w: int, h: int) -> Screenshot:
        """Capture the whole desktop with spectacle or gnome-screenshot, then crop."""
        tool = self._capture_tool
        with tempfile.TemporaryDirectory(prefix="scubadive-") as tmp:
            path = Path(tmp) / "capture.png"
            args = ([tool, "-b", "-n", "-f", "-o", str(path)] if tool == "spectacle"
                    else [tool, "-f", str(path)])
            _run(args, timeout=20)
            # spectacle can return before the file is flushed.
            deadline = time.monotonic() + 2
            while not (path.exists() and path.stat().st_size) and time.monotonic() < deadline:
                time.sleep(0.05)
            if not path.exists():
                raise OSError(f"{tool} wrote no screenshot")
            png = path.read_bytes()
        if len(png) < 24:
            raise OSError(f"{tool} wrote an empty screenshot")
        width, height = struct.unpack_from(">II", png, 16)
        whole = self.displays()[0]
        # HiDPI captures are in device pixels; scale the point rectangle to match.
        scale = width / whole.width if whole.width else 1.0
        if (x, y, w, h) != (0, 0, int(whole.width), int(whole.height)):
            crop = (round(x * scale), round(y * scale), round(w * scale), round(h * scale))
            png = _crop_png(png, *crop)
            width, height = crop[2], crop[3]
        return Screenshot(Picture(w, h), checked_png(png, width, height), display.id, tool)

    def _send(self, *args: str) -> None:
        if not self.dry_run:
            self._require_session()
            _run([self._input, *args])

    @property
    def pointer_unknown(self) -> bool:
        """True on KDE or GNOME Wayland until this adapter has placed the pointer."""
        return bool(self._shell) and not self.dry_run and not self._pointer_known

    def pointer(self) -> PointerState:
        if self._shell and not self.dry_run:
            # ydotool cannot read the pointer and KDE and GNOME expose no portable
            # query, so only a position this adapter set itself is known. Refuse
            # to guess: relative moves and clicks without X,Y need a prior move.
            if not self._pointer_known:
                raise OSError("The pointer position is unknown on KDE or GNOME Wayland. "
                              "Use an absolute move or click X,Y first.")
            return PointerState(self._x, self._y, "main")
        if self.dry_run:
            return PointerState(self._x, self._y, "main")
        self._require_session()
        if self._wayland:
            data = json.loads(_run(["hyprctl", "-j", "cursorpos"]).stdout)
            d = self._display()
            if not isinstance(data, dict) or not {"x", "y"} <= data.keys():
                raise OSError("Hyprland returned no pointer location")
            return PointerState(float(data["x"]) - d.x, float(data["y"]) - d.y, d.id)
        out = _run(["xdotool", "getmouselocation", "--shell"])
        coords = dict(line.split("=", 1) for line in out.stdout.decode().splitlines() if "=" in line)
        if not {"X", "Y"} <= coords.keys():
            raise OSError("xdotool returned no pointer location")
        return PointerState(float(coords["X"]), float(coords["Y"]), "main")

    def move_to(self, x: float, y: float, duration_ms: float = 0.0) -> None:
        if self._shell:
            # ydotool 1.x: absolute moves need --absolute, and coordinates are desktop points.
            self._send("mousemove", "--absolute", "-x", str(int(x)), "-y", str(int(y)))
        elif self._wayland and not self.dry_run:
            d = self._display()
            result = _run(["hyprctl", "dispatch", "movecursor", str(int(x + d.x)), str(int(y + d.y))])
            if result.stdout.strip() != b"ok":
                raise OSError("Hyprland rejected the pointer move")
        else:
            self._send("mousemove", str(int(x)), str(int(y)))
        self._x, self._y = x, y
        self._pointer_known = True
        self._events.append(("move", x, y, duration_ms))

    def _button(self, action: str, button: str) -> None:
        if self._wayland:
            flag = {"mousedown": 0x40, "mouseup": 0x80, "click": 0xC0}[action]
            code = {"left": 0, "right": 1, "middle": 2}[button]
            self._send("click", f"0x{flag | code:02X}")
        else:
            self._send(action, {"left": "1", "right": "3", "middle": "2"}[button])

    def click(self, button: str = "left", count: int = 1) -> None:
        # One call per click run, so a double-click reaches the app as one gesture.
        count = max(1, int(count))
        if self._wayland:
            code = {"left": 0, "right": 1, "middle": 2}[button]
            args = ["click"]
            if count > 1:
                args += ["--repeat", str(count), "--next-delay", "60"]
            self._send(*args, f"0x{0xC0 | code:02X}")
        else:
            args = ["click"]
            if count > 1:
                args += ["--repeat", str(count), "--delay", "60"]
            self._send(*args, {"left": "1", "right": "3", "middle": "2"}[button])
        self._events.append(("click", button, count))

    def mouse_down(self, button: str = "left") -> None:
        self._button("mousedown", button)
        self._events.append(("mouse_down", button))

    def mouse_up(self, button: str = "left") -> None:
        self._button("mouseup", button)
        self._events.append(("mouse_up", button))

    def scroll(self, dy: int, dx: int = 0) -> None:
        if self._shell:
            # ydotool wheel steps; one step is about 60 pixels, like X11.
            steps = [(abs(d) + 59) // 60 * (1 if d > 0 else -1) if d else 0 for d in (dx, dy)]
            if any(steps):
                self._send("mousemove", "--wheel", "-x", str(steps[0]), "-y", str(steps[1]))
            self._events.append(("scroll", dy, dx))
            return
        if self._wayland and not self.dry_run:
            raise OSError("Wayland wheel scrolling is unsupported")
        # X11 has discrete wheel buttons, not pixel deltas.
        for delta, positive, negative in ((dy, "4", "5"), (dx, "7", "6")):
            if delta:
                ticks = (abs(delta) + 59) // 60
                self._send("click", "--repeat", str(ticks), positive if delta > 0 else negative)
        self._events.append(("scroll", dy, dx))

    def _keys(self, keys: list[str], down: bool) -> None:
        names = [k.lower() for k in keys]
        for key in names:
            if key not in KEY_CODES_YDOTOOL:
                raise ValueError(f"Unsupported key {key!r}. Use text for literal text.")
        if self._wayland:
            self._send("key", *(f"{KEY_CODES_YDOTOOL[k]}:{int(down)}" for k in names))
        else:
            self._send("keydown" if down else "keyup", *(X_KEYS.get(k, k) for k in names))

    def key_down(self, key: str, modifiers: list[str] | None = None) -> None:
        self._keys([*(modifiers or []), key], True)
        self._events.append(("key_down", key, tuple(modifiers or [])))

    def key_up(self, key: str, modifiers: list[str] | None = None) -> None:
        self._keys([key, *reversed(modifiers or [])], False)
        self._events.append(("key_up", key, tuple(modifiers or [])))

    def type_text(self, text: str) -> None:
        if not self.dry_run:
            self._require_session()
            if self._shell:
                # From stdin ydotool types literally (no \n or \t escapes) and the
                # text stays out of the process list.
                _run(["ydotool", "type", "--file", "-"], input=text.encode(),
                     timeout=max(10, len(text) // 20))
            elif self._wayland:
                _run(["wtype", "-"], input=text.encode())
            else:
                self._send("type", "--delay", "5", "--", text)
        self._events.append(("type_text", text))

    def symbolic_hotkey(self, name: str) -> None:
        if not self.dry_run:
            raise OSError("Symbolic hotkeys are unsupported on Linux")
        self._events.append(("symbolic_hotkey", name))

    def _copy(self, data: bytes, image: bool = False) -> None:
        if self.dry_run:
            return
        self._require_session()
        if self._wayland:
            args = ["wl-copy", "--type", "image/png"] if image else ["wl-copy"]
        elif image or shutil.which("xclip"):
            args = ["xclip", "-selection", "clipboard"]
            if image:
                args += ["-t", "image/png"]
        else:
            args = ["xsel", "--clipboard", "--input"]
        # Clipboard owners can outlive the parent and inherit its pipes.
        _run(args, input=data, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def set_clipboard(self, text: str) -> None:
        self._copy(text.encode())
        self._events.append(("clipboard", text))

    def set_clipboard_image(self, shot: Screenshot) -> None:
        shot.require_png()
        self._copy(shot.png, image=True)

    def sleep_ms(self, ms: float) -> None:
        self._events.append(("sleep", ms))
        if not self.dry_run and ms > 0:
            time.sleep(ms / 1000.0)
