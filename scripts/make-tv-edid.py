#!/usr/bin/env python3
"""Make a copy of a TV's EDID whose 4K60 mode fits a weaker DP-to-HDMI link.

Some DP-to-HDMI converters cannot carry the standard 4K60 timing (CTA VIC 97, 594 MHz) but do
carry 4K60 with reduced horizontal blanking (540 MHz). Moonlight picks the display mode that
matches the stream from the connector's mode list, so the slower timing only sticks when it is
the only 3840x2160@60 mode the driver sees. This script:

- replaces the 3840x2160@60 detailed timing (DTD) with a reduced-blanking one at --clock MHz
  (horizontal 48/32/80, vertical front porch 8, sync 10, the rest back porch);
- replaces the CTA video codes that need more than the HDMI 1.4 rate at 4K and up (4K 48-120 Hz,
  5K, 8K) with VIC 16 (1080p60) in the video and 4:2:0 video data blocks;
- fixes the block checksums. Everything else (audio, HDMI data blocks) stays as it is.

Do not go below 540 MHz to save more bandwidth: the horizontal blanking (160 pixels here) carries
HDMI audio, and with 80 pixels (529.2 MHz) an LG TV kept the picture but lost the sound.

Read the input on the client from /sys/class/drm/card0-DP-1/edid while the TV is on its input.
Usage: scripts/make-tv-edid.py tv.bin tv-4k60.bin [--clock 540]
"""

import argparse
import sys

# CTA-861 VICs above 340 MHz at 4K and up: 3840x2160 and 4096x2160 at 50/60 Hz, 21:9 4K at 50/60,
# 4K at 48/100/120 Hz, 5K, and 8K and up (193-219).
FAST_VICS = {96, 97, 101, 102, 106, 107} | set(range(114, 128)) | set(range(193, 220))
REPLACEMENT_VIC = 16

H_FRONT, H_SYNC, H_BACK = 48, 32, 80
V_FRONT, V_SYNC = 8, 10


def dtd_info(d):
    clock = (d[0] | d[1] << 8) * 10_000
    hactive = d[2] | (d[4] & 0xF0) << 4
    hblank = d[3] | (d[4] & 0x0F) << 8
    vactive = d[5] | (d[7] & 0xF0) << 4
    vblank = d[6] | (d[7] & 0x0F) << 8
    if clock == 0:
        return None
    refresh = clock / ((hactive + hblank) * (vactive + vblank))
    return clock, hactive, vactive, refresh


def reduced_dtd(original, clock_mhz):
    htotal = 3840 + H_FRONT + H_SYNC + H_BACK
    vtotal = round(clock_mhz * 1e6 / (htotal * 60))
    vblank = vtotal - 2160
    if vblank < V_FRONT + V_SYNC + 1:
        raise SystemExit(f"--clock {clock_mhz} leaves too little vertical blanking")
    clock = round(clock_mhz * 100)
    hblank = htotal - 3840
    d = bytearray(original)
    d[0:2] = clock.to_bytes(2, "little")
    d[2] = 3840 & 0xFF
    d[3] = hblank & 0xFF
    d[4] = (3840 >> 8) << 4 | hblank >> 8
    d[5] = 2160 & 0xFF
    d[6] = vblank & 0xFF
    d[7] = (2160 >> 8) << 4 | vblank >> 8
    d[8] = H_FRONT
    d[9] = H_SYNC
    d[10] = V_FRONT << 4 | V_SYNC
    d[11] = 0
    # Bytes 12-17 (image size, border, flags) stay; the flags keep digital separate sync.
    return bytes(d), vtotal


def dtd_offsets(edid):
    offsets = [0x36, 0x48, 0x5A, 0x6C]
    for base in range(128, len(edid), 128):
        if edid[base] != 0x02:
            continue
        start = edid[base + 2]
        if start < 4:
            continue
        off = base + start
        while off + 18 <= base + 127 and edid[off] | edid[off + 1]:
            offsets.append(off)
            off += 18
    return [o for o in offsets if edid[o] | edid[o + 1]]


def replace_vics(edid, log):
    for base in range(128, len(edid), 128):
        if edid[base] != 0x02:
            continue
        end = base + edid[base + 2]
        off = base + 4
        while off < end:
            tag, length = edid[off] >> 5, edid[off] & 0x1F
            payload = range(off + 1, off + 1 + length)
            if tag == 2:  # video data block
                vic_bytes = payload
            elif tag == 7 and length > 0 and edid[off + 1] == 14:  # YCbCr 4:2:0 video data block
                vic_bytes = payload[1:]
            else:
                vic_bytes = ()
            for i in vic_bytes:
                vic = edid[i]
                if 129 <= vic <= 192:
                    vic &= 0x7F  # native flag
                if vic in FAST_VICS:
                    log.append(f"VIC {vic} -> {REPLACEMENT_VIC} at byte {i}")
                    edid[i] = REPLACEMENT_VIC
            off += 1 + length


def fix_checksums(edid):
    for base in range(0, len(edid), 128):
        edid[base + 127] = (-sum(edid[base:base + 127])) & 0xFF


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("input")
    parser.add_argument("output")
    parser.add_argument("--clock", type=float, default=540.0, help="4K60 pixel clock in MHz (default 540)")
    args = parser.parse_args()

    edid = bytearray(open(args.input, "rb").read())
    if len(edid) < 128 or len(edid) % 128 or edid[0:8] != bytes([0, 255, 255, 255, 255, 255, 255, 0]):
        raise SystemExit(f"{args.input}: not an EDID")
    log = []
    replaced = False
    for off in dtd_offsets(edid):
        info = dtd_info(edid[off:off + 18])
        if info is None:
            continue
        clock, hactive, vactive, refresh = info
        if (hactive, vactive) == (3840, 2160) and abs(refresh - 60) < 0.5 and clock > args.clock * 1e6:
            new, vtotal = reduced_dtd(edid[off:off + 18], args.clock)
            edid[off:off + 18] = new
            log.append(f"DTD at byte {off}: 3840x2160@60 {clock / 1e6:.2f} MHz -> {args.clock:.2f} MHz"
                       f" (htotal 4000, vtotal {vtotal})")
            replaced = True
    if not replaced:
        # Without a 3840x2160@60 DTD the TV's 4K60 is VIC-only; put the reduced timing into DTD 1.
        new, vtotal = reduced_dtd(edid[0x36:0x48], args.clock)
        edid[0x36:0x48] = new
        log.append(f"DTD 1: set to 3840x2160@60 {args.clock:.2f} MHz (htotal 4000, vtotal {vtotal})")
    replace_vics(edid, log)
    fix_checksums(edid)
    open(args.output, "wb").write(edid)
    print("\n".join(log))
    print(f"Wrote {args.output} ({len(edid)} bytes). Check it with: edid-decode {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
