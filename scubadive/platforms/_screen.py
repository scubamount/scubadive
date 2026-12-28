"""Session-local ScreenCaptureKit observations. No audio, files or capture service."""

import threading
import weakref

import CoreMedia as cm
import objc
import Quartz as cg
import ScreenCaptureKit as sc
from Foundation import NSObject

from .base import Screenshot
from . import _macpng

if not hasattr(sc, "SCScreenshotManager"):
    raise ImportError("Screen observations require macOS 14 or later")


def _wait(method, *args):
    done = threading.Event()
    result = []

    def reply(*values):
        result.extend(values)
        done.set()

    method(*args, reply)
    if not done.wait(3):
        raise TimeoutError("ScreenCaptureKit did not respond")
    if result[-1] is not None:
        raise OSError(str(result[-1]))
    return result[0]


def _filter(display, window):
    content = _wait(
        sc.SCShareableContent.getShareableContentExcludingDesktopWindows_onScreenWindowsOnly_completionHandler_,
        True,
        True,
    )
    if window is not None:
        pid, wid = window
        for item in content.windows():
            if item.windowID() == wid and item.owningApplication().processID() == pid:
                return sc.SCContentFilter.alloc().initWithDesktopIndependentWindow_(
                    item
                )
        raise OSError("Selected window is not available")
    for item in content.displays():
        if str(item.displayID()) == display.id:
            return sc.SCContentFilter.alloc().initWithDisplay_excludingWindows_(
                item, []
            )
    raise OSError("Selected display is not available")


class _ScubadiveOutput(
    NSObject,
    protocols=[
        objc.protocolNamed("SCStreamOutput"),
        objc.protocolNamed("SCStreamDelegate"),
    ],
):
    def stream_didStopWithError_(self, stream, error):
        with self.changed:
            self.pixel = self.png = None
            self.bands.clear()
            self.error = str(error)
            self.changed.notify_all()

    def stream_didOutputSampleBuffer_ofType_(self, stream, sample, kind):
        with self.changed:
            if self.error:
                return
            attachments = cm.CMSampleBufferGetSampleAttachmentsArray(sample, False)
            status = (
                attachments[0].get(sc.SCStreamFrameInfoStatus) if attachments else None
            )
            if status == sc.SCFrameStatusComplete:
                self.pixel = cm.CMSampleBufferGetImageBuffer(sample)
                self.png = None
                dirty = attachments[0].get(sc.SCStreamFrameInfoDirtyRects)
                if not dirty:
                    self.bands.clear()
                for rect in dirty or ():
                    _macpng.invalidate(self.bands, rect["Y"], rect["Height"])
            elif status != sc.SCFrameStatusIdle:
                # A suspended or blank stream cannot vouch for the preceding frame.
                self.pixel = self.png = None
                self.bands.clear()
            self.stamp = cm.CMTimeGetSeconds(
                cm.CMSampleBufferGetPresentationTimeStamp(sample)
            )
            self.changed.notify_all()


def _stop(stream, sink):
    with sink.changed:
        sink.error = "Screen observation closed"
        sink.pixel = sink.png = None
        sink.bands.clear()
        sink.changed.notify_all()
    stream.stopCaptureWithCompletionHandler_(None)


class ScreenStream:
    def __init__(self, display, *, window=None):
        self.display = display
        self.target = _filter(display, window)
        config = self.config = sc.SCStreamConfiguration.new()
        scale = self.target.pointPixelScale()
        rect = self.target.contentRect()
        if (rect.size.width, rect.size.height) != (display.width, display.height):
            raise OSError("Capture dimensions differ from the selected target")
        self.size = round(display.width * scale), round(display.height * scale)
        config.setWidth_(self.size[0])
        config.setHeight_(self.size[1])
        config.setColorSpaceName_(cg.kCGColorSpaceSRGB)
        config.setPixelFormat_(cg.kCVPixelFormatType_32BGRA)
        config.setShowsCursor_(False)
        config.setIgnoreShadowsSingleWindow_(True)
        config.setQueueDepth_(3)
        config.setMinimumFrameInterval_(cm.CMTimeMake(1, 60))
        sink = self.sink = _ScubadiveOutput.new()
        sink.changed = threading.Condition()
        sink.stamp = 0
        sink.bands = {}
        sink.error = sink.pixel = sink.png = None
        stream = sc.SCStream.alloc().initWithFilter_configuration_delegate_(
            self.target, config, sink
        )
        ok, error = stream.addStreamOutput_type_sampleHandlerQueue_error_(
            sink, sc.SCStreamOutputTypeScreen, None, None
        )
        if not ok:
            raise OSError(str(error))
        self.close = weakref.finalize(self, _stop, stream, sink)
        try:
            _wait(stream.startCaptureWithCompletionHandler_)
        except BaseException:
            self.close()
            raise

    def read(self):
        with objc.autorelease_pool():
            return self._read()

    def _read(self):
        # Require a compositor tick after the request, including after live review.
        now = cm.CMTimeGetSeconds(cm.CMClockGetTime(cm.CMClockGetHostTimeClock()))
        sink = self.sink
        with sink.changed:
            fresh = sink.changed.wait_for(
                lambda: (
                    sink.error
                    or (
                        sink.stamp >= now
                        and (sink.pixel is not None or sink.png is not None)
                    )
                ),
                timeout=0.12,
            )
            if sink.error:
                raise OSError(sink.error)
            if not fresh:
                sink.pixel = sink.png = None
                sink.bands.clear()
            pixel, png, bands = sink.pixel, sink.png, sink.bands
        if not fresh:
            # Some compositors stop sending idle ticks. Keep the exact same filter.
            sample = _wait(
                sc.SCScreenshotManager.captureSampleBufferWithFilter_configuration_completionHandler_,
                self.target,
                self.config,
            )
            png, _ = _macpng.encode(
                cm.CMSampleBufferGetImageBuffer(sample), self.size, {}
            )
        elif png is None:
            png, updated = _macpng.encode(pixel, self.size, bands)
            with sink.changed:
                if sink.pixel is pixel:
                    sink.pixel = None
                    sink.png = png
                    sink.bands = updated
        return Screenshot(
            self.display.picture(), png, self.display.id, "ScreenCaptureKit"
        )
