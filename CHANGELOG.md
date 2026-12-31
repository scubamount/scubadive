# Changelog

## 0.2.1

- On macOS 14 or later, install the `macos` extra to keep a screen capture
  session open between looks. The platform guide now links to Mac permissions.
- Invalid model lists, missing model IDs and out-of-range ports now give
  a short error instead of a traceback.
- `--port 0` picks a free port and prints the address to use.
- On macOS 27, `scubadive doctor` and the README name the Settings list that
  allows mouse and keyboard input. Apple renamed Accessibility in 27.0 and
  again in 27.3.

## 0.2.0

Cross-platform fixes found in live runs on Windows 11, KDE Plasma Wayland and
X11, ported onto the current engine, plus a first packaged release.

**Linux**

- KDE Plasma and GNOME on Wayland now work: screenshots use `spectacle` or
  `gnome-screenshot` (grim is wlroots-only), geometry comes from XWayland's
  `xrandr`, and input and text go through `ydotool`. Text is sent on stdin, so
  it is typed literally and stays out of the process list. ydotool cannot read
  the pointer back, so relative moves and plain left clicks need an
  absolute `move` or `click X,Y` first, and live review requires explicit
  coordinates there. Hyprland is unchanged.
- A missing `ydotoold` is now an error that names the daemon. ydotool 1.x
  exits 0 in that case, so before this every click failed silently.
- Double- and triple-clicks are one helper call with a 60 ms gap, on Wayland
  and X11, so apps see one gesture.
- Wheel scrolling works on KDE and GNOME Wayland with `exec --live`.

**Windows**

- Typed text is paced in short bursts, so Windows 11 Notepad no longer drops
  or repeats characters. Clicks and key chords are unchanged.

**Sessions and models**

- The system prompt matches the platform: `ctrl` combinations, no Spotlight
  and no Mac-only `confirm` on Windows and Linux. The Mac prompt is
  byte-identical. `scubadive prompt --platform windows` prints it.
- When a reply cannot be parsed, the model is shown the exact line that
  failed and asked to reply again with plain commands.
- The task stays in every request on long runs, not only the first.
- Apostrophes and quotes in `text`, `type`, `label` and `text1` are typed
  as written instead of failing as unbalanced quotes.
- `command` models get the newest screenshot as a temporary PNG, at
  `image_path` in the payload and in `$SCUBADIVE_IMAGE`, so a local vision
  CLI can drive the desktop.
- A `timeout` in a model's settings no longer leaks into the request body.

**Install and setup**

- `scubadive doctor` lists what this machine needs for live input and
  capture, with the fix for each missing piece. It sends no input.
- `scubadive --version`.
- Releases ship a wheel, a source archive and `scubadive-VERSION.pyz`, one
  file that runs with any Python 3.11 or newer and needs no install.
- Install the optional macOS input dependency with `scubadive[macos]`.

Thanks to KeyArgo for the reports, the six pull requests and the replayed
regressions these fixes are based on.

## 0.1.0

First public version.
