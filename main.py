#!/usr/bin/env python3
"""Deterministically copy the repo's entry.png to /output/entry.png.

Stdlib only, no network, no randomness. The image itself is the entry:
a front-page summary of Saturday 5 December 2026's world news.
Revised in session S2: JPEG header parsing factored into image_dimensions().
"""

import argparse
import hashlib
import os
import struct
import sys


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def image_dimensions(data):
    """Return (width, height) parsed from a JPEG header (SOF0/SOF2).

    Takes the raw file bytes; raises ValueError on an unrecognised header.
    """
    if len(data) < 2 or data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG (missing SOI marker)")
    pos = 2
    while True:
        # Skip to the next 0xFF marker byte.
        while pos < len(data) and data[pos] != 0xFF:
            pos += 1
        while pos < len(data) and data[pos] == 0xFF:
            pos += 1
        if pos >= len(data):
            raise ValueError("no SOF marker found in JPEG")
        marker = data[pos]
        pos += 1
        if pos + 2 > len(data):
            raise ValueError("truncated JPEG segment length")
        length = struct.unpack(">H", data[pos:pos + 2])[0]
        pos += 2
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0, SOF1, SOF2
            if pos + 5 > len(data):
                raise ValueError("truncated SOF segment")
            height, width = struct.unpack(">xHH", data[pos:pos + 5])
            return width, height
        # Skip this segment (length includes its own 2 bytes).
        pos += length - 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true",
                        help="re-read the output and verify sha256 + dimensions")
    args = parser.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")

    with open(source, "rb") as src:
        data = src.read()
    with open(dest, "wb") as out:
        out.write(data)

    digest = hashlib.sha256(data).hexdigest()
    print(f"wrote {dest} ({len(data)} bytes, sha256 {digest})")

    if args.verify:
        source_digest = sha256_of(source)
        written_digest = sha256_of(dest)
        if written_digest != source_digest:
            print(f"verify failed: output sha256 {written_digest} != "
                  f"source sha256 {source_digest}", file=sys.stderr)
            return 1
        print("verify ok: sha256 matches source")
        with open(dest, "rb") as f:
            written_data = f.read()
        width, height = image_dimensions(written_data)
        if (width, height) != (1024, 1024):
            print(f"verify failed: dimensions {width}x{height} != 1024x1024",
                  file=sys.stderr)
            return 1
        print("verify ok: dimensions 1024x1024 match source")
    return 0


if __name__ == "__main__":
    sys.exit(main())
