#!/usr/bin/env python3
"""Draw the loading screen's dot for the MoonlightOS Plymouth theme.

    scripts/make-loader-dot.py [output.png]

Default output: ansible/roles/boot/files/plymouth/moonlightos/dot.png, a 64x64 RGBA PNG: a white
disc with a one-pixel anti-aliased edge on a transparent background. The theme scales it with the
screen like the logo and pulses three of them under the logo. Standard library only; the output
is the same on every run.
"""

import math
import pathlib
import struct
import sys
import zlib

SIZE = 64
DEFAULT_OUTPUT = (pathlib.Path(__file__).resolve().parent.parent
                  / "ansible/roles/boot/files/plymouth/moonlightos/dot.png")


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def dot_png(size=SIZE):
    rows = []
    for y in range(size):
        row = bytearray([0])  # filter type: none
        for x in range(size):
            distance = math.hypot(x + 0.5 - size / 2, y + 0.5 - size / 2)
            alpha = max(0.0, min(1.0, size / 2 - 1 - distance))
            row += bytes([255, 255, 255, round(alpha * 255)])
        rows.append(bytes(row))
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)  # 8-bit RGBA
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


def main(argv):
    output = pathlib.Path(argv[0]) if argv else DEFAULT_OUTPUT
    output.write_bytes(dot_png())
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
