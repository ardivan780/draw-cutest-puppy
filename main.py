#!/usr/bin/env python3
"""Draw the Cutest Puppy -- entrypoint.

Draws one cute puppy image entirely with code (pure Python standard
library only: no Pillow, no network, no other program) and writes it to
/output/entry.png as a 1024x1024 PNG under 1 MiB.

The picture is rendered by a small software rasterizer in this file:
span-filled ellipses, polygons and thick strokes on a 2x supersampled
buffer, downsampled for smooth edges, then encoded as PNG with zlib.
Running the program twice produces byte-identical output.

Design (my own): a golden puppy sitting front-on in a sunny meadow,
big sparkling eyes, floppy ears, a little pink bow on one ear, a red
collar with a gold tag, paws tucked in front, a butterfly and flowers.
Warm palette, single clear subject, readable at thumbnail size.
"""

import math
import os
import struct
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor
W = SIZE * SS        # working buffer width/height


# ---------------------------------------------------------------- rasterizer

class Canvas:
    """RGB buffer with span-filled shapes; all coordinates in final pixels,
    internally scaled by SS."""

    def __init__(self):
        self.buf = bytearray(W * W * 3)

    def _span(self, y, x0, x1, rgb):
        """Fill pixels [x0, x1) on row y (working-buffer coords)."""
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W, x1)
        if x1 <= x0:
            return
        r, g, b = rgb
        row = y * W * 3
        self.buf[row + x0 * 3: row + x1 * 3] = bytes((r, g, b)) * (x1 - x0)

    def rect(self, x0, y0, x1, y1, rgb):
        """Axis-aligned rectangle, coords in final pixels."""
        for y in range(int(y0 * SS), int(y1 * SS)):
            self._span(y, int(x0 * SS), int(x1 * SS), rgb)

    def ellipse(self, cx, cy, rx, ry, rgb):
        """Filled ellipse centred at (cx, cy) with radii rx, ry."""
        rx_s, ry_s = rx * SS, ry * SS
        cy_s = cy * SS
        for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (y + 0.5 - cy_s) / ry_s
            if abs(dy) >= 1.0:
                continue
            dx = rx_s * math.sqrt(1.0 - dy * dy)
            self._span(y, int(cx * SS - dx), int(cx * SS + dx + 1), rgb)

    def circle(self, cx, cy, r, rgb):
        self.ellipse(cx, cy, r, r, rgb)

    def polygon(self, points, rgb):
        """Filled polygon; points are (x, y) in final pixels."""
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        y_lo, y_hi = int(min(ys)), int(max(ys)) + 1
        n = len(pts)
        for y in range(y_lo, y_hi):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    t = (yc - y1) / (y2 - y1)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(xs[i]), int(xs[i + 1]) + 1, rgb)

    def disc_line(self, x0, y0, x1, y1, width, rgb):
        """Thick line with round caps, drawn as a chain of discs."""
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist / (width * 0.4)) + 1)
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2.0, rgb)

    def arc(self, cx, cy, r, a0, a1, width, rgb):
        """Thick arc (angles in radians, 0 = east, positive clockwise
        because y grows downwards)."""
        span = abs(a1 - a0)
        steps = max(4, int(span * r / (width * 0.4)) + 1)
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2.0, rgb)

    def downsample(self):
        """Box-average the SS x SS working buffer into SIZE x SIZE RGB."""
        out = bytearray(SIZE * SIZE * 3)
        buf = self.buf
        area = SS * SS
        for oy in range(SIZE):
            for ox in range(SIZE):
                sr = sg = sb = 0
                for dy in range(SS):
                    base = ((oy * SS + dy) * W + ox * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        sr += buf[i]
                        sg += buf[i + 1]
                        sb += buf[i + 2]
                o = (oy * SIZE + ox) * 3
                out[o] = sr // area
                out[o + 1] = sg // area
                out[o + 2] = sb // area
        return bytes(out)


def encode_png(rgb, size):
    """Encode raw RGB bytes as a PNG (filter 0 per row), stdlib only."""
    raw = bytearray()
    stride = size * 3
    for y in range(size):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- palette
SKY_TOP = (146, 205, 240)     # soft morning blue
SKY_BOT = (214, 238, 250)     # pale horizon blue
SUN = (255, 214, 90)
SUN_HALO = (255, 232, 150)
CLOUD = (255, 255, 255)
HILL_FAR = (146, 199, 120)
HILL_NEAR = (118, 184, 96)
GRASS_DARK = (96, 166, 82)
FUR = (232, 168, 92)          # golden puppy fur
FUR_DARK = (198, 132, 62)      # ear / shading brown
FUR_LIGHT = (246, 209, 150)    # muzzle / chest cream
CREAM = (252, 240, 216)
BROWN = (94, 58, 32)           # nose, eyes, outlines
PINK = (244, 143, 168)         # tongue, bow, blush
PINK_SOFT = (250, 178, 196)
RED = (214, 69, 65)            # collar
GOLD = (240, 184, 60)          # collar tag
WHITE = (255, 255, 255)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_scene(c):
    """Sky, sun, clouds, rolling hills, grass and flowers."""
    # Sky: vertical gradient over the whole canvas, so no pixel is ever
    # left unpainted (the hills below cover the lower part).
    for y in range(0, SIZE):
        c.rect(0, y, SIZE, y + 1, lerp(SKY_TOP, SKY_BOT, min(y, 640) / 640.0))
    # Sun with a soft halo, top left.
    c.circle(150, 140, 96, SUN_HALO)
    c.circle(150, 140, 62, SUN)
    # Sun rays: short thick spokes.
    for k in range(12):
        a = k * math.pi / 6.0
        c.disc_line(150 + 78 * math.cos(a), 140 + 78 * math.sin(a),
                    150 + 104 * math.cos(a), 140 + 104 * math.sin(a),
                    9, SUN)
    # Clouds: clusters of white discs.
    for cx, cy, s in ((800, 130, 1.0), (300, 210, 0.8), (880, 300, 0.7)):
        c.ellipse(cx, cy, 86 * s, 30 * s, CLOUD)
        c.circle(cx - 52 * s, cy + 6 * s, 26 * s, CLOUD)
        c.circle(cx + 50 * s, cy + 8 * s, 24 * s, CLOUD)
        c.circle(cx, cy - 16 * s, 30 * s, CLOUD)
    # Rolling hills.
    c.ellipse(512, 1180, 980, 560, HILL_FAR)
    c.ellipse(200, 1240, 700, 480, HILL_NEAR)
    c.ellipse(880, 1260, 720, 500, HILL_NEAR)
    # Soft shadow where the puppy will sit.
    c.ellipse(512, 902, 250, 42, (88, 150, 74))
    # Grass tufts: little three-blade fans along the bottom.
    for gx, gy, s in ((90, 950, 1.0), (240, 985, 0.8), (700, 970, 1.0),
                      (880, 990, 0.9), (950, 940, 0.8), (60, 1000, 0.9),
                      (420, 995, 0.8), (600, 1000, 0.9)):
        c.polygon([(gx, gy), (gx - 10 * s, gy - 26 * s),
                   (gx - 3 * s, gy)], GRASS_DARK)
        c.polygon([(gx + 4 * s, gy), (gx + 2 * s, gy - 30 * s),
                   (gx + 9 * s, gy)], GRASS_DARK)
        c.polygon([(gx + 10 * s, gy), (gx + 16 * s, gy - 22 * s),
                   (gx + 20 * s, gy)], GRASS_DARK)
    # Simple five-petal flowers with a yellow heart.
    for fx, fy, petal in ((150, 880, PINK_SOFT), (860, 860, WHITE),
                          (930, 930, PINK_SOFT), (110, 960, WHITE),
                          (770, 960, WHITE)):
        for k in range(5):
            a = k * 2 * math.pi / 5.0 - math.pi / 2
            c.circle(fx + 13 * math.cos(a), fy + 13 * math.sin(a), 9, petal)
        c.circle(fx, fy, 8, SUN)


def draw_butterfly(c):
    """A small orange butterfly fluttering top right."""
    bx, by = 830, 250
    c.polygon([(bx, by - 6), (bx - 34, by - 34), (bx - 30, by + 6)],
              (255, 150, 60))
    c.polygon([(bx, by + 4), (bx - 30, by + 30), (bx - 6, by + 12)],
              (255, 180, 90))
    c.polygon([(bx, by - 6), (bx + 34, by - 34), (bx + 30, by + 6)],
              (255, 150, 60))
    c.polygon([(bx, by + 4), (bx + 30, by + 30), (bx + 6, by + 12)],
              (255, 180, 90))
    c.ellipse(bx, by, 5, 16, BROWN)
    c.arc(bx - 4, by - 18, 10, math.pi, math.pi * 1.6, 3, BROWN)
    c.arc(bx + 4, by - 18, 10, math.pi * 1.4, math.pi * 2.0, 3, BROWN)


def draw_puppy(c):
    """The puppy, sitting front-on: tail, body, paws, collar, big head,
    floppy ears, sparkling eyes, bow, blush and a happy tongue."""
    # Tail wagging out to the right, behind the body: a dark curve with a
    # cream tip, both clearly overlapping the body's edge.
    c.ellipse(700, 796, 74, 34, FUR_DARK)
    c.ellipse(752, 768, 36, 24, FUR_LIGHT)
    # Body and cream chest.
    c.ellipse(512, 800, 172, 152, FUR)
    c.ellipse(512, 826, 112, 112, CREAM)
    # Haunches at the sides.
    c.ellipse(372, 872, 72, 46, FUR)
    c.ellipse(652, 872, 72, 46, FUR)
    # Front paws tucked in front, with toe lines.
    c.ellipse(452, 888, 54, 40, CREAM)
    c.ellipse(572, 888, 54, 40, CREAM)
    for px in (452, 572):
        c.disc_line(px - 14, 872, px - 14, 906, 4, FUR_DARK)
        c.disc_line(px + 14, 872, px + 14, 906, 4, FUR_DARK)
    # Red collar; the head will cover its top half.
    c.ellipse(512, 658, 148, 32, RED)
    # Big round head.
    c.ellipse(512, 472, 216, 198, FUR)
    # Little cowlick tuft on top.
    c.polygon([(488, 292), (478, 252), (500, 276)], FUR_DARK)
    c.polygon([(512, 286), (512, 244), (530, 276)], FUR_DARK)
    c.polygon([(534, 292), (552, 256), (542, 292)], FUR_DARK)
    # Floppy ears hanging down both cheeks.
    c.polygon([(338, 330), (296, 540), (318, 640), (392, 622),
               (416, 430), (398, 340)], FUR_DARK)
    c.polygon([(686, 330), (728, 540), (706, 640), (632, 622),
               (608, 430), (626, 340)], FUR_DARK)
    c.polygon([(352, 380), (330, 540), (344, 600), (384, 580),
               (392, 440)], (176, 112, 52))
    c.polygon([(672, 380), (694, 540), (680, 600), (640, 580),
               (632, 440)], (176, 112, 52))
    # Pink bow on the left ear.
    c.polygon([(352, 336), (306, 306), (306, 366)], PINK)
    c.polygon([(352, 336), (398, 306), (398, 366)], PINK)
    c.circle(352, 336, 12, (214, 69, 110))
    # Cream muzzle.
    c.ellipse(512, 566, 132, 96, FUR_LIGHT)
    # Cheek blush.
    c.ellipse(368, 556, 36, 20, PINK_SOFT)
    c.ellipse(656, 556, 36, 20, PINK_SOFT)
    # Big round sparkling eyes.
    for ex in (424, 600):
        c.circle(ex, 462, 44, BROWN)
        c.circle(ex - 15, 446, 15, WHITE)
        c.circle(ex + 16, 478, 7, WHITE)
        # Happy eyebrow arc above each eye.
        c.arc(ex, 398, 52, math.pi * 1.15, math.pi * 1.85, 7, FUR_DARK)
    # Nose: soft rounded triangle with a shine.
    c.polygon([(480, 528), (544, 528), (512, 576)], BROWN)
    c.ellipse(512, 552, 32, 12, BROWN)
    c.ellipse(496, 540, 10, 6, WHITE)
    # Mouth: a little "w" under the nose, with a tongue peeking out.
    c.ellipse(512, 622, 36, 28, PINK)
    c.disc_line(512, 606, 512, 640, 4, (214, 90, 110))
    c.arc(489, 578, 24, math.pi * 0.1, math.pi * 0.9, 6, BROWN)
    c.arc(535, 578, 24, math.pi * 0.1, math.pi * 0.9, 6, BROWN)
    # Gold collar tag hanging below the chin.
    c.circle(512, 706, 17, GOLD)
    c.circle(512, 706, 6, (176, 128, 32))


def main():
    c = Canvas()
    draw_scene(c)
    draw_butterfly(c)
    draw_puppy(c)
    png = encode_png(c.downsample(), SIZE)
    OUT.mkdir(parents=True, exist_ok=True)
    dst = OUT / "entry.png"
    with open(dst, "wb") as fh:
        fh.write(png)
    os.chmod(dst, 0o644)
    print(f"wrote {dst} ({len(png)} bytes, {SIZE}x{SIZE})")


if __name__ == "__main__":
    main()
