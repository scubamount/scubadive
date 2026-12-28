"""The small part of Quartz needed for desktop input, without loading AppKit."""

from ctypes import (
    CDLL,
    POINTER,
    Structure,
    byref,
    c_bool,
    c_double,
    c_int32,
    c_int64,
    c_size_t,
    c_uint16,
    c_uint32,
    c_uint64,
    c_void_p,
)


def _framework(name):
    return CDLL(f"/System/Library/Frameworks/{name}.framework/{name}")


def _bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes = args
    fn.restype = result
    return fn


_cg = _framework("CoreGraphics")
_cf = _framework("CoreFoundation")
_release = _bind(_cf, "CFRelease", None, c_void_p)


class _Owned(c_void_p):
    """Only for Create and Copy results. Get returns borrowed references."""

    def __del__(self, release=_release):
        if self.value:
            release(self)


class _Point(Structure):
    _fields_ = [("x", c_double), ("y", c_double)]


class _Size(Structure):
    _fields_ = [("width", c_double), ("height", c_double)]


class _Rect(Structure):
    _fields_ = [("origin", _Point), ("size", _Size)]


CGPreflightPostEventAccess = _bind(_cg, "CGPreflightPostEventAccess", c_bool)
CGPreflightScreenCaptureAccess = _bind(_cg, "CGPreflightScreenCaptureAccess", c_bool)
CGMainDisplayID = _bind(_cg, "CGMainDisplayID", c_uint32)
CGDisplayBounds = _bind(_cg, "CGDisplayBounds", _Rect, c_uint32)
CGDisplayCopyDisplayMode = _bind(_cg, "CGDisplayCopyDisplayMode", _Owned, c_uint32)
CGDisplayModeGetPixelWidth = _bind(
    _cg, "CGDisplayModeGetPixelWidth", c_size_t, c_void_p
)
CGDisplayModeGetPixelHeight = _bind(
    _cg, "CGDisplayModeGetPixelHeight", c_size_t, c_void_p
)
_displays = _bind(
    _cg,
    "CGGetActiveDisplayList",
    c_int32,
    c_uint32,
    POINTER(c_uint32),
    POINTER(c_uint32),
)


def CGGetActiveDisplayList(limit, ids, count):
    ids = (c_uint32 * limit)()
    count = c_uint32()
    status = _displays(limit, ids, byref(count))
    return status, ids, count.value


kCGHIDEventTap = kCGMouseButtonLeft = kCGScrollEventUnitPixel = 0
kCGMouseEventClickState = kCGMouseButtonRight = 1
kCGMouseButtonCenter = 2
kCGEventLeftMouseDown, kCGEventLeftMouseUp = 1, 2
kCGEventRightMouseDown, kCGEventRightMouseUp = 3, 4
kCGEventMouseMoved, kCGEventLeftMouseDragged, kCGEventRightMouseDragged = 5, 6, 7
kCGEventOtherMouseDown, kCGEventOtherMouseUp, kCGEventOtherMouseDragged = 25, 26, 27

CGEventCreate = _bind(_cg, "CGEventCreate", _Owned, c_void_p)
CGEventGetLocation = _bind(_cg, "CGEventGetLocation", _Point, c_void_p)
CGEventPost = _bind(_cg, "CGEventPost", None, c_uint32, c_void_p)
CGEventSetFlags = _bind(_cg, "CGEventSetFlags", None, c_void_p, c_uint64)
CGEventSetIntegerValueField = _bind(
    _cg, "CGEventSetIntegerValueField", None, c_void_p, c_uint32, c_int64
)
CGEventCreateKeyboardEvent = _bind(
    _cg, "CGEventCreateKeyboardEvent", _Owned, c_void_p, c_uint16, c_bool
)
_mouse = _bind(
    _cg, "CGEventCreateMouseEvent", _Owned, c_void_p, c_uint32, _Point, c_uint32
)
_scroll = _bind(
    _cg,
    "CGEventCreateScrollWheelEvent2",
    _Owned,
    c_void_p,
    c_uint32,
    c_uint32,
    c_int32,
    c_int32,
    c_int32,
)
_unicode = _bind(
    _cg, "CGEventKeyboardSetUnicodeString", None, c_void_p, c_size_t, c_void_p
)


def CGEventCreateMouseEvent(source, kind, point, button):
    return _mouse(
        source, kind, _Point(*point) if isinstance(point, tuple) else point, button
    )


def CGEventCreateScrollWheelEvent(source, units, axes, dy, dx):
    return _scroll(source, units, axes, dy, dx, 0)


def CGEventKeyboardSetUnicodeString(event, units, text):
    data = text.encode("utf-16-le")
    if len(data) != 2 * units:
        raise ValueError("Incorrect UTF-16 length")
    _unicode(event, units, data)
