<a href="https://scubamount.github.io/scubadive/"><img src="docs/brand/scubadive.png" width="1280" alt="Scubadive: Give your AI a desktop. A pointer selects a document in a file window."></a>

# Scubadive

**Give your AI a desktop.** Connect your own model to the screen, mouse and keyboard with the [Python controller](#install-the-python-controller). It can use the same menus and dialogs you do, even when an app has no API.

[Follow a PDF export from File to Documents](#try-the-export-walkthrough), then try the chart guide or test what happens when you cancel. The walkthrough simulates the desktop. It never opens your files or calls a model.

**Scubadive Link** is the default build. Use the Mac app or `scubadive-link`
to plan named actions for another Mac or Windows PC. The person at the
destination can decline each action. Only a connection check skips approval.
Link does not transfer screenshots, file contents or arbitrary commands.

## Build and install Link

On Apple silicon with macOS 15 or later, install [Blood 0.0.30](https://github.com/anomalyco/blood/releases/tag/v0.0.30),
Clang 18 or newer (Apple Clang 17 or newer) and the Xcode command line tools. The first build needs
the locked Blood UI packages cached or available to download. From the repo root:

```sh
make
make install PREFIX="$HOME"
"$HOME/bin/scubadive-link" --plan windows:desk --check 'Open Notepad'
```

This prints a plan without making a connection. The app is in
`~/Applications/Scubadive-Link.app`. Keep it there for SSH pairing.
The CLI links to the signed helper inside the app. Neither needs Python.
Installation refuses to replace an existing app or command.

- `make build` is the same as `make`. `make cli` builds only `blood/build/link`.
- `make check-blood` checks the native Mac build, policy tests and packaged command offline. GitHub runs `make check-plan` on Linux for the portable planner and Windows inspector, plus routing, pairing, preview and relay tests.
- `make package` creates `blood/build/Scubadive-Link-macos-arm64.zip` with the app and command. The app is ad hoc signed, not notarized.
- `make windows` stages the [Windows x64 build](blood/windows/README.md#build-the-windows-pair). Finish it on Windows with VS 2022 and the Windows SDK.

See the [Link guide](blood/README.md) for staging with `DESTDIR`, connection
setup and the [routing comparison](blood/README.md#speed-and-safety), including
a Windows regression. Live consent and desktop effects still need a two-person check.

## Python desktop controller

The `scubadive` command controls the local desktop. It does not install or run Link.

[Project site](https://scubamount.github.io/scubadive/) · [Command language](llm-wiki/command-language.md) · [Python and HTTP examples](llm-wiki/recipes.md)

### Install the Python controller

The core needs Python 3.11 or newer and nothing else. For warm Mac sessions,
install from source. The released `scubadive-0.2.0.pyz` predates that option.

| Route | Command |
| --- | --- |
| One file, no install | Download `scubadive-VERSION.pyz` from the [latest release](https://github.com/scubamount/scubadive/releases/latest), then `python3 scubadive-VERSION.pyz doctor` |
| pipx or uv | `pipx install git+https://github.com/scubamount/scubadive` or `uv tool install git+https://github.com/scubamount/scubadive` |
| From a checkout | `python3 -m pip install .` |
| Keep a vision session open on macOS 14 or later | From a checkout, install the `macos` extra with `python3 -m pip install '.[macos]'` |

For a new Mac checkout, use a virtual environment so pip leaves the system
Python alone:

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install .
```

The source build calls macOS directly for the mouse, keyboard and display.
On older Macs or without the `macos` extra, it takes a new screenshot with
`screencapture` for each look. For the image clipboard or a missing Quartz
binding, use `python3 -m pip install '.[macos]'`. With pipx or uv, install
`'scubadive[macos] @ git+https://github.com/scubamount/scubadive'`.
For a downloaded `.pyz`, install `pyobjc-framework-Quartz` in the Python
that runs it. If uv says its bin directory is not on your PATH, use the
full path it printed.

Then ask your machine what it is missing:

```sh
scubadive doctor
```

`doctor` names each helper that live input and capture need on this platform,
says whether it is installed, and prints the fix. It sends no input.

### Mac permissions

Two lists in **System Settings > Privacy & Security** matter. Add the terminal
or app that you start Scubadive from to both.

For mouse and keyboard input, the list depends on your macOS version:

| macOS | List |
| --- | --- |
| 27.3 or later | **System & App Protection Override** |
| 27.0 to 27.2 | **Device Control and Data Access** |
| 26 or earlier | **Accessibility** |

On 27.3 or later, click **+**, add the terminal and choose **Override System
Protections**. **Choose Apps** is not enough, because Scubadive sends input to
the whole screen. If the terminal is already listed and `scubadive doctor`
still reports a problem, remove it and add it again.

For screenshots, use **Screen & System Audio Recording** (called **Screen
Recording** on older systems).

These permissions belong to the terminal, so every program you run in it gets
them. Reopen the terminal and run `scubadive doctor` again. It checks existing
permissions without requesting them.

Without input access, macOS refuses clicks and typing. Without Screen
Recording, capture fails before a picture goes to the model. You can
rehearse in memory without either permission. `run --vision` sends the
whole display, so close private windows before using it.

On macOS 14 or later, run `python3 -m pip install '.[macos]'` and configure
a vision model. Use `scubadive run --vision` without a prompt to keep one
session open. Add `--live` to review and send real input. The
first look starts a ScreenCaptureKit stream. It keeps the latest display
image in memory until `:quit`, hangup or session close. After a live click,
the next look waits for changed pixels or up to 450 ms of quiet. A change
does not prove that the intended action succeeded. Review still checks
the picture again before sending input. A separate `exec` command still starts a new process.

On one Mac with our own 320 × 90 point test panel, a warm session took
**34 ms to read the digits, 31 ms to deliver a reviewed click and 108 ms
for the full look, click and read-back loop**. These are separate medians
from seven runs with local Tesseract, after warm-up. They exclude model
thinking time. The test watched just the panel, not the whole display.

### Linux setup

| Desktop | Input | Screenshots |
| --- | --- | --- |
| X11 | `xdotool` | ImageMagick `import` or `scrot` |
| Hyprland | `ydotool` + `hyprctl` | `grim`, text with `wtype` |
| KDE Plasma (Wayland) | `ydotool` | `spectacle`, geometry from `xrandr` |
| GNOME (Wayland) | `ydotool` | `gnome-screenshot`, geometry from `xrandr` |

`ydotool` needs its daemon running with access to `/dev/uinput`:

```sh
sudo ydotoold --socket-path="$XDG_RUNTIME_DIR/.ydotool_socket" --socket-own="$(id -u):$(id -g)" &
export YDOTOOL_SOCKET="$XDG_RUNTIME_DIR/.ydotool_socket"
```

If the daemon is not reachable, input fails with an error that names
`ydotoold`. On KDE and GNOME, ImageMagick is needed only to capture one
monitor of several or a region. ydotool cannot read the pointer position, so
start with an absolute `move X,Y` or `click X,Y` before relative moves or
plain clicks. Known limit: KDE's edge barrier can stop the
pointer at monitor borders, so absolute positioning is reliable on the display
at the desktop origin.

## Try the export walkthrough

![Scubadive: Give your AI a desktop. A pointer selects a document in a file window.](site/dist/assets/og-card.png)
Open [the local site](site/dist/index.html) in a browser. The desktop cycles
through an export, a guide to the chart tool and a test of the Cancel button.
Choose **Pause** to inspect a step. With reduced motion enabled, choose **Play**
to start. Select **Watch it work** and scroll to follow the export from the
File menu to Documents. **Pause motion** in the page header stops everything
that loops, the demo too. The examples do not access your files or call a
model.

From a checkout with Python 3.11 or newer, run the same input commands:

```sh
python3 -m scubadive exec --platform memory 'move 92,60\nclick 92,60\nclick 126,165\nclick 296,165\ntext Reef survey\nclick 431,252\nclick 552,73'
```

Each line reports `dispatched` with `simulated` evidence. The CLI records
input events in memory. Only the site demo adds a simulated editor and folder.
No PDF is written. See [recipes](llm-wiki/recipes.md) for recording and replay.

## Choose what runs

**Literal commands.** `exec` reads commands from an argument or stdin. It
rehearses them in memory by default. `parse` shows the parsed commands without
executing them. `python3 -m pip install .` installs the `scubadive` command.

**A model.** The [example config](examples/config.toml) defaults to `echo`,
a fixed reply that ignores the request. Put `--config` before the subcommand.

```sh
python3 -m scubadive --config examples/config.toml models
python3 -m scubadive --config examples/config.toml run --model echo "rehearse"
```

To try another model, set `base_url` and `model` to match a running
OpenAI-compatible server. This request sends text to that server. It still
uses a simulated mouse.

```sh
python3 -m scubadive --config examples/config.toml run --model local "Move to 80,60 and inspect the pointer."
```

**Python.** Swap the fixed reply for a [provider](llm-wiki/models.md) or a
Python object with `complete(messages)`. Test the receiving side separately:

```python
from contextlib import closing
from scubadive import MemoryPlatform, ModelSpec, Session

screen = MemoryPlatform()
script = ModelSpec(id="demo", provider="echo", extra={
    "reply": "move 92,60\nclick 92,60"
})
with closing(Session(script, platform=screen)) as session:
    session.send("Find and open File")
    assert not session.last_error
    assert screen.events[-1] == ("click", "left", 1, 92, 60)
```

## Before using a desktop

| Option | What it permits |
| --- | --- |
| `run --vision` | Sends the full display to the selected model before each decision. Input stays simulated unless you also select `--live`. |
| `run --live` | Asks for approval in a terminal before each self-contained command. No automatic screenshots without `--vision`. |
| `exec --live` | Sends your literal commands directly, without a review prompt. Do not pipe model output here. Add `--vision` for capture commands. |
| `serve` | Accepts local HTTP requests. Only simulated input. Its configured provider can still receive requests. |

`dispatched` means the adapter accepted the action. It does not prove an app
changed. The [platform guide](llm-wiki/platforms.md) separates installation,
helper checks and native tests for Linux, macOS, Windows and WSL.

Only the `--record` file omits prompts, typed content, coordinates and images.
The terminal, HTTP results, events and optional `--persist` history can contain
private text. See [review limits](llm-wiki/recipes.md).

## Python and site development

The site plays the walkthrough offline. For the original 12-second
[HyperFrames composition](https://hyperframes.heygen.com/developers/overview),
run `python3 tools/export_walkthrough.py export.html` with a new output path.
It uses the same four steps and embeds the original illustrations and fonts.

Install `pytest` for tests. The Python core uses the standard library. Native
input and capture have separate dependencies.

```sh
python3 -m pytest scubadive/tests -q
python3 -m compileall -q scubadive
python3 tools/build_wiki.py --check
python3 tools/build_site.py --check
```

GitHub runs the Python checks on Linux and Windows with Python 3.11 and 3.12.
Before merging, run `tools/check-mac.sh --report` on a Mac with `uv` and the
[Link build tools](blood/README.md). It tests the last commit in clean copies,
including `make check-blood`, and posts the result to GitHub. Omit `--report`
to keep the result local.

After changing the source or guides, run both generators without `--check`,
wiki first. The [wiki index](llm-wiki/index.md) links to the generated CLI,
configuration, error, event, schema and test references.

Keep `site/dist/assets` in place when rebuilding the pages. The site check
verifies the finished files and README picture against [SHA256SUMS](site/SHA256SUMS).
If a file differs, restore it from the same revision. The older `site/assets`
files are for the original walkthrough export, not the current Pages site.

### Releasing the Python controller

1. Set the same version in `pyproject.toml` and `scubadive/__init__.py`, and
   add a `## VERSION` section to [CHANGELOG.md](CHANGELOG.md).
2. Run `tools/check-mac.sh` on a Mac. It must pass on the exact commit you
   will tag. It builds the release files once and tests them with Python 3.11,
   3.12 and 3.13.
3. Push a tag: `git tag vVERSION && git push origin vVERSION`.

The Release workflow builds the wheel, source archive and `.pyz` once, tests
those exact files on Linux and Windows with Python 3.11 to 3.13, then
creates the GitHub Release with `SHA256SUMS` and build provenance. Verify a
download with `gh attestation verify FILE --repo scubamount/scubadive`. PyPI
publishing runs only when the repository variable `PUBLISH_PYPI` is `true` and
PyPI trusted publishing is configured for the `pypi` environment.

## Python controller origins and scope

Scubadive is a clean-room Python implementation of a desktop command language.
The [research notes](FINDINGS.md) and [evidence](rea-evidence/) describe the
original app. The [protocol](docs/PROTOCOL.md) and [architecture](docs/ARCHITECTURE.md)
describe this package. Drawings are stored as data and do not appear on your screen. There is no
microphone, WebRTC session, sign-in or remote pairing.

## License

The code is open under the [MIT License](LICENSE).
The Scuba Labs name, signs, pictures, films and design are not part of that license.
See [third-party notices](THIRD_PARTY_NOTICES.md) for the fonts and previously released files.
