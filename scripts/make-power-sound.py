#!/usr/bin/env python3
"""Generate the MoonlightOS power sound: an original, synthesized console-style beep.

    scripts/make-power-sound.py [--freq HZ] [--length SECONDS] [output.wav]

Default output: ansible/roles/power/files/moonlightos-power.wav (48 kHz, 16-bit, mono).
The client plays the same file at boot, after resume, before suspend and before power-off.
Standard library only and fully deterministic.

Shape: one short, high, steady electronic "beep", like a console's power-button buzzer:
  0.00 s  silence, so the HDA codec is awake before the first sample that matters
  0.15 s  the beep: an almost pure 4 kHz sine (a trace of 3rd harmonic), 3 ms attack, held flat
          for --length seconds (200 ms), then a 6 ms release
  -> a quiet, short room-like tail (about -20 dB, gone after ~0.2 s)

No saturation: it would add odd harmonics and make the beep sound harsh. A 4 kHz tone is easy for
the M720q's tiny internal speaker and very present to the ear, so it is loud enough as it is.
"""

import argparse
import math
import pathlib
import struct
import wave

RATE = 48000
PAD = 0.15
TAIL = 0.35
DEFAULT_FREQ = 4000.0
DEFAULT_LENGTH = 0.20
PEAK = 10 ** (-1.0 / 20)
TWO_PI = 2 * math.pi

DEFAULT_OUTPUT = (
    pathlib.Path(__file__).resolve().parent.parent
    / "ansible/roles/power/files/moonlightos-power.wav"
)


def idx(seconds):
    return int(round(seconds * RATE))


def beep(buf, freq, length):
    start = idx(PAD)
    partials = [(1, 1.0), (3, 0.012)]  # (harmonic, gain): 3rd at about -38 dB
    end = start + idx(length + 0.05)
    for i in range(start, min(end, len(buf))):
        s = (i - start) / RATE
        attack = 0.5 - 0.5 * math.cos(math.pi * s / 0.003) if s < 0.003 else 1.0
        release = 1.0 if s < length else math.exp(-(s - length) / 0.006)
        phase = TWO_PI * freq * s
        tone = sum(g * math.sin(h * phase) for h, g in partials)
        buf[i] += attack * release * tone


def reverb(dry, rt60=0.3, wet=0.12):
    """Mono Schroeder reverb: four damped parallel combs, then two all-passes."""
    out = [0.0] * len(dry)
    for delay_ms in (23.1, 27.7, 31.3, 35.9):
        d = idx(delay_ms / 1000)
        g = 10 ** (-3 * (delay_ms / 1000) / rt60)
        line = [0.0] * d
        lp = 0.0
        pos = 0
        for i, x in enumerate(dry):
            y = line[pos]
            lp = 0.5 * y + 0.5 * lp
            line[pos] = x + g * lp
            pos = (pos + 1) % d
            out[i] += y / 4
    for delay_ms, g in ((5.0, 0.7), (1.7, 0.7)):
        d = idx(delay_ms / 1000)
        line = [0.0] * d
        pos = 0
        for i, x in enumerate(out):
            buffered = line[pos]
            y = -g * x + buffered
            line[pos] = x + g * y
            pos = (pos + 1) % d
            out[i] = y
    return [x + wet * r for x, r in zip(dry, out)]


def master(buf):
    peak = max(abs(x) for x in buf) or 1.0
    buf[:] = [x * PEAK / peak for x in buf]
    # Cosine fade over the last 0.2 s; hard silence before the pad ends.
    fade = idx(0.2)
    for n in range(fade):
        buf[len(buf) - fade + n] *= 0.5 * (1 + math.cos(math.pi * n / fade))
    for i in range(idx(PAD)):
        buf[i] = 0.0


def render(freq, length):
    buf = [0.0] * idx(PAD + length + TAIL)
    beep(buf, freq, length)
    buf = reverb(buf)
    master(buf)
    return buf


def write_wav(path, samples):
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = b"".join(struct.pack("<h", int(round(max(-1.0, min(1.0, x)) * 32767))) for x in samples)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(frames)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("output", nargs="?", type=pathlib.Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--freq", type=float, default=DEFAULT_FREQ, help=f"beep pitch in Hz (default {DEFAULT_FREQ:g})")
    parser.add_argument("--length", type=float, default=DEFAULT_LENGTH, help=f"held part in seconds (default {DEFAULT_LENGTH:g})")
    args = parser.parse_args()
    write_wav(args.output, render(args.freq, args.length))
    print(f"wrote {args.output} ({args.freq:g} Hz, {args.length:g} s beep, {RATE} Hz 16-bit mono)")


if __name__ == "__main__":
    main()
