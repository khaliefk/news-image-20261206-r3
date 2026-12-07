#!/usr/bin/env python3
"""Grader entrypoint for the 6 December 2026 news-image entry.

Copies the bundled entry.png to the output directory (the
MAKEFUN_OUTPUT_DIR environment variable when set, else /output),
after checking the picture against the gate limits from RULES.txt:
a whole PNG or JPEG, at most 1 MiB, at most 1024 by 1024 pixels.
PNG chunks are walked with their CRCs; JPEG segments are walked to
the end marker. Any failed check removes the output, reports the
reason on stderr, and exits nonzero. Standard library only, no
network, no clock, no randomness: two runs write identical bytes.
"""
import hashlib
import os
import struct
import sys
import zlib
from pathlib import Path

MAX_BYTES = 1048576
MAX_W = 1024
MAX_H = 1024
PNG_SIG = b"\x89PNG\r\n\x1a\n"


def fail(msg):
    print(f"main.py: {msg}", file=sys.stderr)
    return 1


def png_size(data):
    """(width, height) of a whole PNG, or raise ValueError."""
    if len(data) < 8 or data[:8] != PNG_SIG:
        raise ValueError("not a PNG")
    pos = 8
    size = None
    seen_iend = False
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        end = pos + 8 + length + 4
        if end > len(data):
            raise ValueError(f"PNG chunk {ctype!r} overruns the file")
        crc_stored = struct.unpack(">I", data[pos + 8 + length:end])[0]
        crc_actual = zlib.crc32(data[pos + 4:pos + 8 + length]) & 0xFFFFFFFF
        if crc_stored != crc_actual:
            raise ValueError(f"PNG chunk {ctype.decode('latin1')} has a bad CRC")
        if size is None and ctype != b"IHDR":
            raise ValueError("first PNG chunk is not IHDR")
        if ctype == b"IHDR":
            if length != 13:
                raise ValueError("IHDR chunk has the wrong length")
            size = struct.unpack(">II", data[pos + 8:pos + 16])
        if ctype == b"IEND":
            seen_iend = True
            pos = end
            break
        pos = end
    if size is None:
        raise ValueError("PNG has no IHDR")
    if not seen_iend or pos != len(data):
        raise ValueError("PNG does not end with IEND")
    return size


def jpeg_size(data):
    """(width, height) of a whole JPEG, or raise ValueError."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise ValueError("not a JPEG")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("JPEG does not end with its end marker")
    pos = 2
    size = None
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("JPEG segment does not start with a marker")
        marker = data[pos + 1]
        if marker == 0xFF:
            pos += 1
            continue
        if marker == 0x01 or 0xD0 <= marker <= 0xD8:
            pos += 2
            continue
        if marker == 0xD9:
            break
        seg_len = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if seg_len < 2 or pos + 2 + seg_len > len(data):
            raise ValueError("JPEG segment overruns the file")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            size = (width, height)
            break
        if marker == 0xDA:
            break
        pos += 2 + seg_len
    if size is None:
        raise ValueError("JPEG has no frame header")
    return size


def check_picture(data):
    """Return (width, height) when the picture passes the gate limits."""
    if not data:
        raise ValueError("entry.png is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.png is {len(data)} bytes (max {MAX_BYTES})")
    if data[:8] == PNG_SIG:
        width, height = png_size(data)
    elif data[:2] == b"\xff\xd8":
        width, height = jpeg_size(data)
    else:
        raise ValueError("entry.png is neither PNG nor JPEG by its first bytes")
    if width < 1 or height < 1:
        raise ValueError(f"entry.png has zero size {width}x{height}")
    if width > MAX_W or height > MAX_H:
        raise ValueError(f"entry.png is {width}x{height} (max {MAX_W}x{MAX_H})")
    return width, height


def main():
    here = Path(__file__).resolve().parent
    src = here / "entry.png"
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    out = out_dir / "entry.png"
    try:
        data = src.read_bytes()
        width, height = check_picture(data)
    except (OSError, ValueError) as exc:
        return fail(str(exc))
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        written = out.read_bytes()
    except OSError as exc:
        return fail(str(exc))
    if hashlib.sha256(written).digest() != hashlib.sha256(data).digest():
        try:
            out.unlink()
        except OSError:
            pass
        return fail("output bytes differ from entry.png")
    print(f"wrote {out} ({len(data)} bytes, {width}x{height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
