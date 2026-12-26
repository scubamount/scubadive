<a href="https://scubamount.github.io/scubadive/"><img src="docs/brand/github-header.png" width="1280" alt="Scubadive. Give your AI a desktop."></a>

# Scubadive

**Give your AI a desktop.** Connect a model to the mouse, keyboard
and screen through Python. It uses the same menus and dialogs you do, so an
app needs no API.

[Project site](https://scubamount.github.io/scubadive/) · [Command language](llm-wiki/command-language.md) · [Python and HTTP examples](llm-wiki/recipes.md)

## Scubadive Link

[Build the native Blood app](blood/README.md) to request a specific action
on another Mac or a Windows PC. Review the plan on the sending Mac. The person
at the destination can decline each action. A connection check needs no
desktop input. Link does not send screenshots, file contents or arbitrary
commands. It is a separate application, not a new backend for the Python CLI.

The [routing comparison](blood/README.md#speed-and-safety) includes a Windows
regression. Live consent and desktop effects still need a two-person check.

## Install

Scubadive needs Python 3.11 or newer and nothing else.

| Route | Command |
| --- | --- |
| One file, no install | Download `scubadive-VERSION.pyz` from the [latest release](https://github.com/scubamount/scubadive/releases/latest), then `python3 scubadive-VERSION.pyz doctor` |
| pipx or uv | `pipx install git+https://github.com/scubamount/scubadive` or `uv tool install git+https://github.com/scubamount/scubadive` |
| From a checkout | `python3 -m pip install .` |

For live input on macOS, add the Quartz bindings: install
`'scubadive[macos] @ git+https://github.com/scubamount/scubadive'` with pipx or uv,
or `'.[macos]'` from a checkout. The single file needs `pyobjc-framework-Quartz`
in the Python that runs it.

Then ask your machine what it is missing:

```sh
scubadive doctor
```

`doctor` names each helper that live input and capture need on this platform,
says whether it is installed, and prints the fix. It sends no input.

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

![Scubadive highlights Export in a simulated report editor. Beside it, an orange sun melts into the sea over the words Give your AI a desktop.](site/assets/og-card.png)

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

## Development

To reuse the four scroll scenes as a 12-second [HyperFrames composition](https://hyperframes.heygen.com/developers/overview),
run `python3 tools/export_walkthrough.py export.html` with a new output path.
The HTML embeds the illustrations and fonts. Preview it in a browser or load it
in a HyperFrames host with the runtime enabled to seek between scenes. The
site uses native scrolling and needs no player or network request for playback.

Install `pytest` for tests. The Python core uses the standard library. Native
input and capture have separate dependencies.

```sh
python3 -m pytest scubadive/tests -q
python3 -m compileall -q scubadive
python3 tools/build_wiki.py --check
python3 tools/build_site.py --check
```

After changing the source or guides, run both generators without `--check`,
wiki first. The [wiki index](llm-wiki/index.md) links to the generated CLI,
configuration, error, event, schema and test references.

### Releasing

1. Set the same version in `pyproject.toml` and `scubadive/__init__.py`, and
   add a `## VERSION` section to [CHANGELOG.md](CHANGELOG.md).
2. Push a tag: `git tag vVERSION && git push origin vVERSION`.

The Release workflow builds the wheel, source archive and `.pyz` once, tests
those exact files on macOS, Windows and Linux with Python 3.11 to 3.13, then
creates the GitHub Release with `SHA256SUMS` and build provenance. Verify a
download with `gh attestation verify FILE --repo scubamount/scubadive`. PyPI
publishing runs only when the repository variable `PUBLISH_PYPI` is `true` and
PyPI trusted publishing is configured for the `pypi` environment.

## Origins and scope

Scubadive is a clean-room Python implementation of a desktop command language.
The [research notes](FINDINGS.md) and [evidence](rea-evidence/) describe the
original app. The [protocol](docs/PROTOCOL.md) and [architecture](docs/ARCHITECTURE.md)
describe this package. Drawings are stored as data and do not appear on your screen. There is no
microphone, WebRTC session, sign-in or remote pairing.

## License

MIT, see [`LICENSE`](LICENSE). The files listed in [`flame-carbon.json`](flame-carbon.json)
come from Scuba Labs under Apache-2.0, and the fonts of the site are under the OFL.
See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
