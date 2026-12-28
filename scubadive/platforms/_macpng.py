"""Lossless RGB PNG with independently replaceable scanline bands."""

import ctypes as c
import hashlib
import math
import struct
import zlib

import Quartz as cg


class _Buffer(c.Structure):
    _fields_ = [
        ("data", c.c_void_p),
        ("height", c.c_ulong),
        ("width", c.c_ulong),
        ("stride", c.c_size_t),
    ]


_convert = c.CDLL(
    "/System/Library/Frameworks/Accelerate.framework/Accelerate"
).vImageConvert_BGRA8888toRGB888
_convert.argtypes = [c.POINTER(_Buffer), c.POINTER(_Buffer), c.c_uint32]
_convert.restype = c.c_long
_combine = c.CDLL("/usr/lib/libz.1.dylib").adler32_combine
_combine.argtypes = [c.c_ulong, c.c_ulong, c.c_longlong]
_combine.restype = c.c_ulong


def _chunk(kind, data):
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(data, zlib.crc32(kind)))
    )


_ROWS = 64


def invalidate(bands, y, height):
    for first in range(int(y) // _ROWS * _ROWS, math.ceil(y + height), _ROWS):
        bands.pop(first, None)


def _compress(part, stride, width, height):
    # Every row starts with PNG filter 0. vImage writes RGB, skipping that byte.
    row = 1 + 3 * width
    rgb = bytearray(height * row)
    src = _Buffer(c.addressof(c.c_char.from_buffer(part)), height, width, stride)
    dst = _Buffer(c.addressof(c.c_char.from_buffer(rgb)) + 1, height, width, row)
    if _convert(c.byref(src), c.byref(dst), 0):
        raise OSError("Cannot convert display pixels")
    codec = zlib.compressobj(level=3, wbits=-15)
    return codec.compress(rgb) + codec.flush(zlib.Z_SYNC_FLUSH), zlib.adler32(rgb)


def _encode(raw, stride, width, height, previous):
    # Each deflater starts with an empty dictionary and ends on a byte boundary.
    parts = [b"\x78\x01"]
    checksum = 1
    bands = {}
    for first in range(0, height, _ROWS):
        count = min(height - first, _ROWS)
        part = raw[first * stride : (first + count) * stride]
        key = hashlib.sha256(part).digest()
        saved = previous.get(first)
        if not saved or saved[0] != key:
            saved = key, *_compress(part, stride, width, count)
        bands[first] = saved
        parts.append(saved[1])
        checksum = _combine(checksum, saved[2], count * (1 + 3 * width))
    # End the combined deflate stream with an empty final block and one checksum.
    parts.append(struct.pack(">2BI", 3, 0, checksum))
    header = struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", b"".join(parts))
        + _chunk(b"IEND", b"")
    )
    return png, bands


def encode(pixel, size, previous):
    if (
        pixel is None
        or cg.CVPixelBufferGetPixelFormatType(pixel) != cg.kCVPixelFormatType_32BGRA
    ):
        raise OSError("Expected a BGRA display buffer")
    width = cg.CVPixelBufferGetWidth(pixel)
    height = cg.CVPixelBufferGetHeight(pixel)
    stride = cg.CVPixelBufferGetBytesPerRow(pixel)
    if (width, height) != size or stride < 4 * width:
        raise OSError("Unexpected display buffer dimensions")
    if cg.CVPixelBufferLockBaseAddress(pixel, cg.kCVPixelBufferLock_ReadOnly):
        raise OSError("Cannot read display buffer")
    try:
        raw = cg.CVPixelBufferGetBaseAddress(pixel).as_buffer(stride * height)
        return _encode(raw, stride, width, height, previous)
    finally:
        cg.CVPixelBufferUnlockBaseAddress(pixel, cg.kCVPixelBufferLock_ReadOnly)
