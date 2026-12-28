"""Only synthetic images and test doubles. Never open a display stream in CI."""

import random
import sys
import zlib
from types import SimpleNamespace

import pytest

from scubadive.platforms import macos
from scubadive.platforms.base import DisplayInfo, Screenshot, checked_png


@pytest.fixture
def capture(monkeypatch):
    class Stream:
        closed = False
        frames = iter((b"old", b"old", b"old", b"new"))

        def read(self):
            return Screenshot(display.picture(), next(self.frames))

        def close(self):
            self.closed = True

    display = DisplayInfo("panel", 0, 0, 1, 1, True)
    stream = Stream()
    monkeypatch.setitem(
        sys.modules,
        "scubadive.platforms._screen",
        SimpleNamespace(ScreenStream=lambda *a, **k: stream),
    )
    permission = SimpleNamespace(CGPreflightScreenCaptureAccess=lambda: True)
    platform = SimpleNamespace(_display=lambda: display, _quartz=lambda: permission)
    return macos._Observer(platform, window=(3, 4)), stream, permission


def test_first_look_after_click_ignores_repeated_frames(capture):
    observer, _, _ = capture
    assert observer.read().png == b"old"
    observer.after_input()
    assert observer.read().png == b"new"


def test_unchanged_panel_finishes_after_quiet_time(capture, monkeypatch):
    observer, _, _ = capture
    assert observer.read().png == b"old"
    clock = iter([10.0, 10.1, 10.5])
    monkeypatch.setattr(macos, "time", SimpleNamespace(monotonic=lambda: next(clock)))
    observer.after_input()
    assert observer.read().png == b"old"
    assert observer.read().png == b"new"


def test_permission_loss_stops_capture_and_does_not_fall_back(capture):
    observer, stream, permission = capture
    observer.read()
    permission.CGPreflightScreenCaptureAccess = lambda: False
    with pytest.raises(PermissionError):
        observer.read()
    assert stream.closed
    permission.CGPreflightScreenCaptureAccess = lambda: True
    with pytest.raises(OSError, match="closed"):
        observer.read()


def test_display_switch_stops_stream_before_reading_new_target(capture):
    observer, stream, _ = capture
    observer.platform._display = lambda: DisplayInfo("other", 0, 0, 1, 1)
    with pytest.raises(OSError, match="Display changed"):
        observer.read()
    assert stream.closed


def test_window_cannot_fall_back_to_display_when_bindings_are_absent(monkeypatch):
    monkeypatch.setitem(sys.modules, "scubadive.platforms._screen", None)
    platform = SimpleNamespace(
        _display=lambda: DisplayInfo("panel", 0, 0, 1, 1),
        _quartz=lambda: SimpleNamespace(CGPreflightScreenCaptureAccess=lambda: True),
    )
    with pytest.raises(OSError, match="window|Window"):
        macos._Observer(platform, window=(3, 4))


@pytest.mark.skipif(sys.platform != "darwin", reason="Requires Accelerate")
def test_partial_retina_updates_decode_to_exact_rgb_with_padding():
    pytest.importorskip("Quartz")
    from scubadive.platforms import _macpng

    rng = random.Random(8932)
    for width, height in [(1, 1), (7, 64), (13, 65), (17, 193)]:
        stride = 4 * width + 12
        pixels = bytearray(rng.randbytes(height * stride))
        bands = {}
        for y in (0, height // 2, height - 1, 0):
            pixels[y * stride : y * stride + 4] = rng.randbytes(4)
            png, bands = _macpng._encode(
                memoryview(pixels), stride, width, height, bands
            )
            checked_png(png, width, height)
            payload = png.index(b"IDAT") + 4
            length = int.from_bytes(png[payload - 8 : payload - 4], "big")
            decoded = zlib.decompress(png[payload : payload + length])
            rows = bytearray()
            for start in range(0, len(pixels), stride):
                rows.append(0)
                for offset in range(start, start + 4 * width, 4):
                    rows.extend(pixels[offset : offset + 3][::-1])
            assert decoded == rows
