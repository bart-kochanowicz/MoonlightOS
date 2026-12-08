#!/usr/bin/env python3
"""Draw the MoonlightOS boot logo: an original crescent and the word "MoonlightOS".

    scripts/make-boot-logo.py [--preview FRAME.png] [output.png]

Default output: ansible/roles/boot/files/plymouth/moonlightos/logo.png (RGBA, transparent
background). The Plymouth theme shows it centred on black, scaled by screen width / 3840, so it is
drawn 1:1 for the TV's 3840x2160 mode. --preview also writes the whole 3840x2160 frame (logo on
black, placed as the theme places it), to judge the result before it reaches the client.
Standard library only and fully deterministic.

Shapes, all anti-aliased from the distance to each shape's edge:
  - the crescent: a disc minus a second, offset disc, with a soft glow around it
  - the word: a small geometric stroke alphabet (straight lines and circular arcs with round
    ends), defined below for the letters it needs, since there is no font library
  - "Moonlight" in moonlight white, "OS" in a cool blue accent
"""

import argparse
import array
import math
import pathlib
import struct
import zlib

FRAME_W, FRAME_H = 3840, 2160
DEFAULT_OUTPUT = (
    pathlib.Path(__file__).resolve().parent.parent
    / "ansible/roles/boot/files/plymouth/moonlightos/logo.png"
)

# Colours (sRGB 0-255).
MOON = (238, 242, 250)
ACCENT = (141, 180, 255)
GLOW = (170, 196, 255)

# Layout in pixels at 3840x2160.
MOON_R = 190.0  # crescent: outer disc radius
CUT_R = 160.0  # disc cut out of it
CUT_DX, CUT_DY = 92.0, -58.0  # cut disc centre relative to the outer one (up and to the right)
GLOW_ALPHA = 0.22
GLOW_SIGMA = 70.0
CAP = 104.0  # cap height of the word
STROKE = 0.115  # stroke width in cap heights
X_HEIGHT = 0.70
DESCENT = 0.30
TRACKING = 0.20  # space between glyph ink boxes, in cap heights
GAP = 110.0  # between the crescent and the cap line of the word
MARGIN = 200  # transparent border, so the glow fades out inside the image


# --- Shapes: each returns the distance from a point (x right, y up, in em) to its centre line. ---


class Segment:
    def __init__(self, a, b):
        self.a, self.b = a, b

    def distance(self, x, y):
        (ax, ay), (bx, by) = self.a, self.b
        dx, dy = bx - ax, by - ay
        length2 = dx * dx + dy * dy
        t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / length2))
        return math.hypot(x - ax - t * dx, y - ay - t * dy)

    def bounds(self):
        (ax, ay), (bx, by) = self.a, self.b
        return min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)


class Arc:
    """Circular arc from angle start to angle end (degrees, counter-clockwise if end > start)."""

    def __init__(self, centre, radius, start, end):
        self.c, self.r = centre, radius
        self.lo, self.hi = (start, end) if end >= start else (end, start)
        self.ends = [self.point(start), self.point(end)]

    def point(self, angle):
        a = math.radians(angle)
        return self.c[0] + self.r * math.cos(a), self.c[1] + self.r * math.sin(a)

    def distance(self, x, y):
        cx, cy = self.c
        angle = math.degrees(math.atan2(y - cy, x - cx))
        while angle < self.lo:
            angle += 360.0
        while angle > self.lo + 360.0:
            angle -= 360.0
        if angle <= self.hi:
            return abs(math.hypot(x - cx, y - cy) - self.r)
        return min(math.hypot(x - px, y - py) for px, py in self.ends)

    def bounds(self):
        cx, cy = self.c
        return cx - self.r, cy - self.r, cx + self.r, cy + self.r


def circle(centre, radius):
    return Arc(centre, radius, 0.0, 360.0)


# --- Glyphs: (ink width, shapes), centre lines in cap heights, baseline at y = 0. ---

H = STROKE / 2  # half stroke: centre lines sit this far inside the ink box


def glyph_m():
    w = 0.86
    return w, [
        Segment((H, H), (H, 1 - H)),
        Segment((H, 1 - H), (w / 2, 0.22)),
        Segment((w / 2, 0.22), (w - H, 1 - H)),
        Segment((w - H, 1 - H), (w - H, H)),
    ]


def glyph_o():
    r = (X_HEIGHT - STROKE) / 2
    return X_HEIGHT, [circle((X_HEIGHT / 2, X_HEIGHT / 2), r)]


def arch(left, width, top):
    """The arch of n and h: left stem side to right stem, as an arc and the right stem."""
    r = (width - STROKE) / 2
    cx, cy = left + H + r, top - H - r
    return [Arc((cx, cy), r, 180.0, 0.0), Segment((cx + r, cy), (cx + r, H))]


def glyph_n():
    w = 0.58
    return w, [Segment((H, H), (H, X_HEIGHT - H))] + arch(0.0, w, X_HEIGHT)


def glyph_h():
    w = 0.58
    return w, [Segment((H, H), (H, 1 - H))] + arch(0.0, w, X_HEIGHT)


def glyph_l():
    return STROKE, [Segment((H, H), (H, 1 - H))]


def glyph_i():
    return STROKE, [Segment((H, H), (H, X_HEIGHT - H)), Segment((H, 0.92 - H), (H, 0.92 - H))]


def glyph_g():
    r = (X_HEIGHT - STROKE) / 2
    c = (X_HEIGHT / 2, X_HEIGHT / 2)
    right = X_HEIGHT - H
    hook_r = r * 0.95
    hook_c = (X_HEIGHT / 2 + (r - hook_r), -DESCENT + H + hook_r)
    return X_HEIGHT, [
        circle(c, r),
        Segment((right, X_HEIGHT - H), (right, hook_c[1])),
        Arc(hook_c, hook_r, -155.0, 0.0),
    ]


def glyph_t():
    w = 0.38
    stem = 0.15
    return w, [Segment((stem, 0.94 - H), (stem, H)), Segment((H, X_HEIGHT - H), (w - H, X_HEIGHT - H))]


def glyph_cap_o():
    return 1.0, [circle((0.5, 0.5), 0.5 - H)]


def glyph_s():
    r_top = 0.205
    r_bottom = (1 - STROKE - 2 * r_top) / 2
    w = 2 * r_bottom + STROKE
    cx = w / 2
    top_c = (cx + (r_bottom - r_top), 1 - H - r_top)
    bottom_c = (cx, H + r_bottom)
    return w, [Arc(top_c, r_top, 35.0, 270.0), Arc(bottom_c, r_bottom, 90.0, -145.0)]


WORD = [
    (glyph_m, MOON),
    (glyph_o, MOON),
    (glyph_o, MOON),
    (glyph_n, MOON),
    (glyph_l, MOON),
    (glyph_i, MOON),
    (glyph_g, MOON),
    (glyph_h, MOON),
    (glyph_t, MOON),
    (glyph_cap_o, ACCENT),
    (glyph_s, ACCENT),
]


# --- Rendering ---


class Layer:
    """Coverage (0-1) of one colour, combined with max() so overlapping strokes do not add up."""

    def __init__(self, width, height, colour):
        self.width, self.height, self.colour = width, height, colour
        self.cov = array.array("d", bytes(8 * width * height))

    def stroke(self, shape, half_width, to_px, scale):
        x0, y0, x1, y1 = shape.bounds()
        pad = half_width + 1.0 / scale
        (px0, py1), (px1, py0) = to_px(x0 - pad, y0 - pad), to_px(x1 + pad, y1 + pad)
        hw_px = half_width * scale
        for py in range(max(0, int(py0)), min(self.height, int(py1) + 2)):
            for px in range(max(0, int(px0)), min(self.width, int(px1) + 2)):
                ex, ey = (px + 0.5 - to_px.x0) / scale, (to_px.base - (py + 0.5)) / scale
                c = hw_px + 0.5 - shape.distance(ex, ey) * scale
                if c > 0.0:
                    i = py * self.width + px
                    c = min(c, 1.0)
                    if c > self.cov[i]:
                        self.cov[i] = c


class ToPx:
    """Maps em coordinates (y up, baseline 0) to pixels (y down)."""

    def __init__(self, x0, base, scale):
        self.x0, self.base, self.scale = x0, base, scale

    def __call__(self, x, y):
        return self.x0 + x * self.scale, self.base - y * self.scale


def crescent_edges(outer_c, outer_r, cut_c, cut_r):
    """The crescent's outline: the outer circle's arc outside the cut disc, and the cut circle's
    arc inside the outer disc, both between the two points where the circles cross."""
    (ax, ay), (bx, by) = outer_c, cut_c
    d = math.hypot(bx - ax, by - ay)
    along = (d * d + outer_r * outer_r - cut_r * cut_r) / (2 * d)
    across = math.sqrt(outer_r * outer_r - along * along)
    ux, uy = (bx - ax) / d, (by - ay) / d
    mid = (ax + along * ux, ay + along * uy)
    p1 = (mid[0] - across * uy, mid[1] + across * ux)
    p2 = (mid[0] + across * uy, mid[1] - across * ux)

    def angle(c, p):
        return math.degrees(math.atan2(p[1] - c[1], p[0] - c[0]))

    def arc_through(c, r, start, end, towards):
        """The arc of circle (c, r) from start to end that contains the direction `towards`."""
        a1, a2 = angle(c, start), angle(c, end)
        while a2 <= a1:
            a2 += 360.0
        t = angle(c, towards)
        while t < a1:
            t += 360.0
        return Arc(c, r, a1, a2) if t <= a2 else Arc(c, r, a2, a1 + 360.0)

    away = (2 * ax - bx, 2 * ay - by)  # outer arc: the side facing away from the cut
    return [arc_through(outer_c, outer_r, p1, p2, away), arc_through(cut_c, cut_r, p1, p2, outer_c)]


def word_width():
    widths = [make()[0] for make, _ in WORD]
    return (sum(widths) + TRACKING * (len(widths) - 1)) * CAP


def render():
    text_w = word_width()
    content_w = max(text_w, 2 * MOON_R)
    width = int(math.ceil(content_w)) + 2 * MARGIN
    moon_top = MARGIN
    cap_line = moon_top + 2 * MOON_R + GAP
    baseline = cap_line + CAP
    height = int(math.ceil(baseline + DESCENT * CAP)) + MARGIN
    width += width % 2
    height += height % 2

    mx, my = width / 2, moon_top + MOON_R
    cx, cy = mx + CUT_DX, my + CUT_DY
    glow = Layer(width, height, GLOW)
    moon = Layer(width, height, MOON)
    edges = crescent_edges((mx, my), MOON_R, (cx, cy), CUT_R)
    reach = int(MOON_R + 3 * GLOW_SIGMA)
    for py in range(max(0, int(my) - reach), min(height, int(my) + reach + 1)):
        for px in range(max(0, int(mx) - reach), min(width, int(mx) + reach + 1)):
            x, y = px + 0.5, py + 0.5
            inside = math.hypot(x - mx, y - my) < MOON_R and math.hypot(x - cx, y - cy) > CUT_R
            # Exact distance to the crescent's outline, so the glow follows its shape.
            d = min(edge.distance(x, y) for edge in edges)
            sdf = -d if inside else d
            i = py * width + px
            moon.cov[i] = max(0.0, min(1.0, 0.5 - sdf))
            if sdf > -1.0:
                glow.cov[i] = GLOW_ALPHA * math.exp(-((max(sdf, 0.0) / GLOW_SIGMA) ** 2))

    text = {MOON: Layer(width, height, MOON), ACCENT: Layer(width, height, ACCENT)}
    pen = (width - text_w) / 2
    for make, colour in WORD:
        w, shapes = make()
        to_px = ToPx(pen, baseline, CAP)
        for shape in shapes:
            text[colour].stroke(shape, H, to_px, CAP)
        pen += (w + TRACKING) * CAP

    return width, height, [glow, moon, text[MOON], text[ACCENT]]


def composite(width, height, layers):
    """Layers over each other in order; returns straight-alpha RGBA rows (bytes)."""
    rows = []
    for py in range(height):
        row = bytearray(4 * width)
        for px in range(width):
            i = py * width + px
            r = g = b = a = 0.0
            for layer in layers:
                c = layer.cov[i]
                if c <= 0.0:
                    continue
                lr, lg, lb = layer.colour
                r = lr / 255 * c + r * (1 - c)
                g = lg / 255 * c + g * (1 - c)
                b = lb / 255 * c + b * (1 - c)
                a = c + a * (1 - c)
            if a > 0.0:
                o = 4 * px
                row[o] = round(255 * min(1.0, r / a))
                row[o + 1] = round(255 * min(1.0, g / a))
                row[o + 2] = round(255 * min(1.0, b / a))
                row[o + 3] = round(255 * a)
        rows.append(bytes(row))
    return rows


def png(path, width, height, rows, colour_type):
    """colour_type 6: RGBA rows, 2: RGB rows. Filter 0 on every row, zlib level 9."""

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    raw = b"".join(b"\x00" + row for row in rows)
    header = struct.pack(">IIBBBBB", width, height, 8, colour_type, 0, 0, 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def preview(path, width, height, rows):
    """The logo on black, centred in a 3840x2160 frame, as moonlightos.script places it."""
    left, top = (FRAME_W - width) // 2, (FRAME_H - height) // 2
    black = bytes(3 * FRAME_W)
    frame = []
    for fy in range(FRAME_H):
        y = fy - top
        if not 0 <= y < height:
            frame.append(black)
            continue
        line = bytearray(black)
        src = rows[y]
        for x in range(width):
            a = src[4 * x + 3]
            if a:
                o = 3 * (left + x)
                for k in range(3):
                    line[o + k] = (src[4 * x + k] * a + 127) // 255
        frame.append(bytes(line))
    png(path, FRAME_W, FRAME_H, frame, 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("output", nargs="?", type=pathlib.Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--preview", type=pathlib.Path, help="also write the 3840x2160 frame here")
    args = parser.parse_args()
    width, height, layers = render()
    rows = composite(width, height, layers)
    png(args.output, width, height, rows, 6)
    print(f"wrote {args.output} ({width}x{height} RGBA)")
    if args.preview:
        preview(args.preview, width, height, rows)
        print(f"wrote {args.preview} ({FRAME_W}x{FRAME_H} preview)")


if __name__ == "__main__":
    main()
