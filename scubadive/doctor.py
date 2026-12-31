"""`scubadive doctor`: say what this machine can do and what to install.

Read-only. It looks up tools on PATH and reads environment variables. It does
not move the pointer, press keys, take a screenshot or contact a model.
"""

from __future__ import annotations

import os
import platform as _platform
import shutil
import sys
from dataclasses import dataclass
from importlib.util import find_spec

from . import __version__
from .platforms import detect_platform


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    fix: str = ""
    required: bool = True  # optional helpers do not affect readiness


def _tool(name: str) -> bool:
    return shutil.which(name) is not None


def _linux_checks() -> list[Check]:
    session = os.environ.get("XDG_SESSION_TYPE", "").lower() or (
        "wayland"
        if os.environ.get("WAYLAND_DISPLAY")
        else "x11"
        if os.environ.get("DISPLAY")
        else ""
    )
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "") or "unknown"
    checks = [
        Check(
            "display session",
            bool(session),
            f"{session or 'none'} on {desktop}",
            "Run from a graphical session (WAYLAND_DISPLAY or DISPLAY must be set).",
        )
    ]
    low = desktop.lower()
    hypr = bool(os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")) or "hyprland" in low
    shell = "kde" in low or "gnome" in low
    if session == "wayland":
        runtime = os.environ.get("XDG_RUNTIME_DIR", "")
        socket = os.environ.get("YDOTOOL_SOCKET") or (
            os.path.join(runtime, ".ydotool_socket")
            if runtime
            else "/tmp/.ydotool_socket"
        )
        try:
            import stat

            live = stat.S_ISSOCK(os.stat(socket).st_mode)
        except OSError:
            live = False
        checks.append(
            Check(
                "input (ydotool)",
                _tool("ydotool"),
                "pointer and keys",
                "Install ydotool 1.x (apt/dnf/pacman install ydotool).",
            )
        )
        checks.append(
            Check(
                "ydotoold socket",
                live,
                socket,
                "Start ydotoold and export YDOTOOL_SOCKET; see README, Linux setup.",
            )
        )
        if shell:
            capture = "spectacle" if "kde" in low else "gnome-screenshot"
            checks += [
                Check(
                    "geometry (xrandr)",
                    _tool("xrandr"),
                    "monitor size via XWayland",
                    "Install x11-xserver-utils (xrandr).",
                ),
                Check(
                    f"capture ({capture})",
                    _tool(capture),
                    "screenshots",
                    f"Install {capture}.",
                ),
                Check(
                    "crop (ImageMagick)",
                    _tool("magick") or _tool("convert"),
                    "only for one monitor of several, or a region",
                    "Install imagemagick.",
                    required=False,
                ),
            ]
        else:
            # Hyprland and any other wlroots compositor use the Hyprland path.
            checks += [
                Check(
                    "geometry (hyprctl)",
                    _tool("hyprctl"),
                    "monitors and pointer",
                    "Comes with Hyprland; other wlroots compositors are not supported yet.",
                ),
                Check("capture (grim)", _tool("grim"), "screenshots", "Install grim."),
                Check("text (wtype)", _tool("wtype"), "typing", "Install wtype."),
            ]
        checks.append(
            Check(
                "clipboard (wl-copy)",
                _tool("wl-copy"),
                "screenshotToClipboard",
                "Install wl-clipboard.",
                required=False,
            )
        )
    elif session == "x11":
        checks += [
            Check(
                "input (xdotool)",
                _tool("xdotool"),
                "pointer, keys and text",
                "Install xdotool.",
            ),
            Check(
                "geometry (xrandr)",
                _tool("xrandr") or _tool("xdotool"),
                "monitor size",
                "Install x11-xserver-utils.",
            ),
            Check(
                "capture (import or scrot)",
                _tool("import") or _tool("scrot"),
                "screenshots",
                "Install imagemagick or scrot.",
            ),
            Check(
                "clipboard (xclip)",
                _tool("xclip"),
                "screenshotToClipboard",
                "Install xclip.",
                required=False,
            ),
        ]
    return checks


def _mac_input_fix() -> str:
    """Name the Settings list that allows input on this macOS.

    Apple renamed Accessibility in 27.0 and split it in 27.3, where Choose Apps
    lets an app control single apps but still refuses events for the whole screen.
    """
    release = tuple(int(n) for n in _platform.mac_ver()[0].split(".") if n)
    where = "System Settings > Privacy & Security"
    if release >= (27, 3):
        return (
            f"Open {where} > System & App Protection Override. If your terminal is "
            "listed, remove it first. Click +, add it, choose Override System "
            "Protections, then reopen it."
        )
    pane = "Device Control and Data Access" if release >= (27,) else "Accessibility"
    return f"Allow your terminal under {where} > {pane}, then reopen it."


def _mac_checks() -> list[Check]:
    from .platforms.macos import _load_quartz

    quartz = _load_quartz()
    checks = [
        Check(
            "Quartz",
            quartz is not None,
            "pointer, keys and displays",
            "Add pyobjc-framework-Quartz to this Python; see README, Install.",
        ),
        Check(
            "screencapture", _tool("screencapture"), "screenshots", "Ships with macOS."
        ),
        Check(
            "AppKit",
            find_spec("AppKit") is not None,
            "only for copying images",
            "Install the macos extra for the image clipboard.",
            required=False,
        ),
    ]
    if quartz is not None:
        for name, test, detail, fix in (
            (
                "Accessibility",
                "CGPreflightPostEventAccess",
                "mouse and keyboard",
                _mac_input_fix(),
            ),
            (
                "Screen Recording",
                "CGPreflightScreenCaptureAccess",
                "screenshots",
                "Allow your terminal under System Settings > Privacy & Security > "
                "Screen Recording, then reopen it.",
            ),
        ):
            allowed = getattr(quartz, test, None)
            checks.append(
                Check(
                    name,
                    bool(allowed and allowed()),
                    detail,
                    fix,
                )
            )
    return checks


def _windows_checks() -> list[Check]:
    ps = (
        _tool("powershell")
        or _tool("pwsh")
        or _tool("powershell.exe")
        or _tool("pwsh.exe")
    )
    return [
        Check(
            "PowerShell",
            ps,
            "input and capture via user32",
            "Windows PowerShell 5.1 ships with Windows.",
        )
    ]


def run(as_json: bool = False) -> int:
    name = detect_platform()
    checks = {
        "macos": _mac_checks,
        "linux": _linux_checks,
        "windows": _windows_checks,
        "wsl": _windows_checks,
    }.get(name, lambda: [])()
    py_ok = sys.version_info >= (3, 11)
    head = [
        Check("python", py_ok, _platform.python_version(), "Use Python 3.11 or newer.")
    ]
    rows = head + checks
    ready = all(c.ok for c in rows if c.required)
    if as_json:
        import json

        print(
            json.dumps(
                {
                    "version": __version__,
                    "platform": name,
                    "ready": ready,
                    "checks": [c.__dict__ for c in rows],
                },
                indent=2,
            )
        )
        return 0 if ready else 1
    print(f"scubadive {__version__} on {name} ({_platform.platform(terse=True)})")
    for c in rows:
        mark = "ok " if c.ok else "-- " if c.required else "?  "
        line = f"  {mark}{c.name:28} {c.detail}"
        print(line if c.ok or not c.fix else f"{line}\n       fix: {c.fix}")
    print(
        "  memory rehearsal works everywhere: scubadive exec --platform memory 'click 10,10'"
    )
    print(
        "ready for live input" if ready else "some live features need the fixes above"
    )
    return 0 if ready else 1
