#!/usr/bin/env python3
"""Retro mission patch: NIGHT SHIFT / AUTONOMOUS OPERATOR.

Pure standard library only (the grading sandbox has no PIL): shapes are
rasterised into an RGB buffer at double size, box-downsampled to
1024x1024, and encoded as PNG via zlib/struct. The curved lettering is
drawn from a hand-defined 5x7 dot-matrix font, one glyph at a time.
Deterministic, offline.
Output: $MAKEFUN_OUTPUT_DIR/entry.png, else /output/entry.png,
else ./entry.png.
"""
import math
import os
import random
import struct
import zlib

SS = 2
SIDE = 1024
DEV = SIDE * SS


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Painter:
    """Tiny shape rasteriser working in logical 1024x1024 coordinates."""

    def __init__(self):
        self.buf = bytearray(DEV * DEV * 3)
        self._tables = {}

    def _span(self, row, x_lo, x_hi, col, alpha=1.0):
        if row < 0 or row >= DEV:
            return
        x_lo = max(0, int(x_lo))
        x_hi = min(DEV - 1, int(x_hi))
        if x_hi < x_lo:
            return
        start = (row * DEV + x_lo) * 3
        n = x_hi - x_lo + 1
        if alpha >= 0.999:
            self.buf[start:start + 3 * n] = bytes(col) * n
            return
        for ch in range(3):
            key = (col[ch], round(alpha, 3))
            table = self._tables.get(key)
            if table is None:
                src, a = key
                table = bytes(round(src * a + d * (1 - a)) for d in range(256))
                self._tables[key] = table
            seg = slice(start + ch, start + ch + 3 * n, 3)
            self.buf[seg] = bytes(self.buf[seg]).translate(table)

    def rect(self, x, y, w, h, col, alpha=1.0):
        for row in range(int(y * SS), int((y + h) * SS)):
            self._span(row, x * SS, (x + w) * SS - 1, col, alpha)

    def vgrad(self, y0, y1, top, bottom):
        rows = max(1, int((y1 - y0) * SS))
        for i in range(rows):
            self._span(int(y0 * SS) + i, 0, DEV - 1,
                       mix(top, bottom, i / max(1, rows - 1)))

    def ellipse(self, cx, cy, rx, ry, col, alpha=1.0):
        for row in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = (row / SS - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(row, (cx - dx) * SS, (cx + dx) * SS - 1, col, alpha)

    def circle(self, cx, cy, r, col, alpha=1.0):
        self.ellipse(cx, cy, r, r, col, alpha)

    def poly(self, pts, col, alpha=1.0):
        ys = [p[1] for p in pts]
        n = len(pts)
        for row in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = row / SS
            hits = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            hits.sort()
            for i in range(0, len(hits) - 1, 2):
                self._span(row, hits[i] * SS, hits[i + 1] * SS - 1, col, alpha)

    def rrect(self, x, y, w, h, r, col, alpha=1.0):
        self.rect(x + r, y, w - 2 * r, h, col, alpha)
        self.rect(x, y + r, w, h - 2 * r, col, alpha)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, col, alpha)

    def stroke(self, x1, y1, x2, y2, w, col, alpha=1.0):
        steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / max(1.0, w * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, alpha)

    def path(self, pts, w, col, alpha=1.0):
        for i in range(len(pts) - 1):
            self.stroke(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                        w, col, alpha)

    def arc(self, cx, cy, r, a0, a1, w, col, alpha=1.0, ry=None):
        ry = r if ry is None else ry
        steps = max(8, int(abs(a1 - a0) * max(r, ry) / max(1.0, w * 0.35)))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + math.cos(a) * r, cy + math.sin(a) * ry)
            if prev is not None:
                self.stroke(prev[0], prev[1], p[0], p[1], w, col, alpha)
            prev = p

    def ring(self, cx, cy, r, w, col, alpha=1.0, ry=None):
        self.arc(cx, cy, r, 0, math.tau, w, col, alpha, ry=ry)

    def curve(self, p0, p1, p2, w, col, alpha=1.0):
        prev = p0
        for i in range(1, 41):
            t = i / 40
            p = ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                 (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            self.stroke(prev[0], prev[1], p[0], p[1], w, col, alpha)
            prev = p

    def star(self, cx, cy, r, col, alpha=1.0, rot=-math.pi / 2):
        pts = []
        for i in range(10):
            a = rot + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.45
            pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
        self.poly(pts, col, alpha)

    def sparkle(self, cx, cy, r, col):
        """Four-point retro star."""
        self.poly([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22),
                   (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
                   (cx, cy + r), (cx - r * 0.22, cy + r * 0.22),
                   (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)], col)

    def save(self, path):
        raw = bytearray()
        buf = self.buf
        for y in range(SIDE):
            raw.append(0)
            r0 = (2 * y) * DEV * 3
            r1 = (2 * y + 1) * DEV * 3
            for x in range(SIDE):
                i0 = r0 + 6 * x
                i1 = r1 + 6 * x
                raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
                raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2)
                raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2)

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", SIDE, SIDE, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(png)
        return len(png)


# ------------------------------------------------------- dot-matrix font ---
# Hand-defined 5x7 glyphs; only the letters the patch needs.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    " ": ("00000",) * 7,
}


def arc_text(p, text, cx, cy, radius, cell, col, bottom=False):
    """Dot-matrix lettering along a circular arc, centred top or bottom.

    Top text reads left-to-right with letter tops pointing outward;
    bottom text reads left-to-right with letter tops pointing inward,
    the classic embroidered-patch arrangement.
    """
    pitch = 6.4 * cell                       # arc length per character
    step = pitch / radius                    # ...as an angle
    start = -(len(text) - 1) / 2 * step      # offset from arc centre
    for i, ch in enumerate(text):
        if bottom:
            ang = math.pi / 2 - (start + i * step)
        else:
            ang = -math.pi / 2 + (start + i * step)
        radial = (math.cos(ang), math.sin(ang))
        # reading direction (letter's local +x)
        right = (radial[1], -radial[0]) if bottom else (-radial[1], radial[0])
        for row_i, row in enumerate(FONT[ch]):
            down = (row_i - 3) * cell        # letter's local +y from centre
            # top letters: down = toward centre; bottom letters: outward
            r_here = radius + down if bottom else radius - down
            for col_i, bit in enumerate(row):
                if bit != "1":
                    continue
                dx = (col_i - 2) * cell
                x = cx + radial[0] * r_here + right[0] * dx
                y = cy + radial[1] * r_here + right[1] * dx
                p.circle(x, y, cell * 0.47, col)


# ---------------------------------------------------------------- scene ---
def draw():
    p = Painter()
    navy, deep = C("#16294f"), C("#0b1630")
    cream, orange, gold = C("#fff3d6"), C("#f2762e"), C("#ffd34d")
    teal, red = C("#2fa8a0"), C("#e84f3d")
    # night-sky backdrop outside the patch
    p.vgrad(0, 1024, C("#101f42"), C("#070f24"))
    rng = random.Random(1115)
    for _ in range(220):
        x, y = rng.uniform(0, 1024), rng.uniform(0, 1024)
        if math.hypot(x - 512, y - 512) > 500:
            p.circle(x, y, rng.uniform(1.2, 3.4), cream, alpha=rng.uniform(0.35, 0.95))
    for x, y, r in ((84, 120, 22), (940, 96, 17), (70, 918, 18), (952, 936, 24)):
        p.sparkle(x, y, r, gold)
    # patch body: cream rim, orange ring with stitching, navy lettering band
    p.circle(512, 524, 486, C("#060d20"), alpha=0.65)         # drop shadow
    p.circle(512, 512, 484, cream)
    p.circle(512, 512, 458, orange)
    for i in range(72):                                       # stitch dashes
        a = i * math.tau / 72
        p.arc(512, 512, 470, a, a + 0.045, 6, cream)
    p.circle(512, 512, 442, navy)
    p.ring(512, 512, 442, 5, gold)
    # inner field
    p.circle(512, 512, 336, C("#1d3a6e"))
    p.ring(512, 512, 336, 7, cream)
    # retro striped sun behind the operator
    p.circle(512, 486, 196, orange)
    p.circle(512, 486, 196, gold, alpha=0.35)
    for i, y in enumerate(range(520, 668, 30)):
        half = math.sqrt(max(0, 196 ** 2 - (y - 486) ** 2))
        p.rect(512 - half, y, 2 * half, 11, C("#1d3a6e"))
    # crescent moon and stars inside the field
    p.circle(318, 330, 62, cream)
    p.circle(348, 312, 54, C("#1d3a6e"))
    p.sparkle(716, 318, 30, gold)
    p.sparkle(648, 246, 19, cream)
    p.sparkle(300, 500, 20, cream)
    p.sparkle(740, 540, 17, gold)
    rng = random.Random(77)
    for _ in range(90):
        a, rr = rng.uniform(0, math.tau), 330 * math.sqrt(rng.uniform(0, 1))
        p.circle(512 + math.cos(a) * rr, 512 + math.sin(a) * rr,
                 rng.uniform(1.4, 3.6), cream, alpha=rng.uniform(0.4, 1.0))
    # dashed orbit ring, tilted, with a little satellite riding it
    tilt = -0.32
    prev = None
    for i in range(121):
        a = i * math.tau / 120
        lx, ly = math.cos(a) * 308, math.sin(a) * 112
        pt = (512 + lx * math.cos(tilt) - ly * math.sin(tilt),
              500 + lx * math.sin(tilt) + ly * math.cos(tilt))
        if prev is not None and (i // 4) % 2 == 0:
            p.stroke(prev[0], prev[1], pt[0], pt[1], 7, gold)
        prev = pt
    sx, sy = 782, 392
    p.rrect(sx - 26, sy - 20, 52, 40, 10, cream)
    p.poly([(sx - 26, sy), (sx - 84, sy - 26), (sx - 84, sy + 14), (sx - 26, sy + 12)], teal)
    p.poly([(sx + 26, sy), (sx + 84, sy - 26), (sx + 84, sy + 14), (sx + 26, sy + 12)], teal)
    p.circle(sx, sy, 11, red)
    p.stroke(sx, sy - 20, sx + 14, sy - 48, 6, cream)
    p.circle(sx + 16, sy - 52, 8, gold)
    # horizon stripes clipped to the inner field
    for y, h, col in ((742, 26, teal), (776, 22, orange), (806, 18, gold)):
        half = math.sqrt(max(0, 336 ** 2 - (y + h / 2 - 512) ** 2)) - 14
        p.rect(512 - half, y, 2 * half, h, col)

    # ---- the autonomous operator: robot head, suit, coffee ----
    p.poly([(414, 848), (438, 688), (586, 688), (610, 848)], cream)   # suit
    p.poly([(462, 848), (478, 712), (546, 712), (562, 848)], navy)
    p.circle(512, 762, 26, orange)
    p.star(512, 762, 16, cream)
    p.stroke(446, 716, 372, 792, 40, cream)                            # arms
    p.stroke(578, 716, 664, 772, 40, cream)
    p.circle(366, 798, 27, orange)
    # coffee mug in the right hand, steam curling up
    p.rrect(640, 736, 84, 72, 14, red)
    p.arc(732, 772, 26, -1.25, 1.25, 13, red)
    p.ellipse(682, 740, 42, 12, C("#6b3a22"))
    p.star(682, 776, 17, cream)
    p.curve((664, 716), (646, 688), (668, 658), 8, cream, alpha=0.9)
    p.curve((698, 716), (716, 688), (694, 658), 8, cream, alpha=0.9)
    # head
    p.rrect(492, 656, 40, 40, 10, teal)                                # neck
    p.circle(372, 548, 36, orange)                                     # ear dials
    p.circle(372, 548, 18, gold)
    p.circle(652, 548, 36, orange)
    p.circle(652, 548, 18, gold)
    p.rrect(384, 430, 256, 238, 58, cream)
    p.rrect(404, 452, 216, 160, 44, deep)                              # face screen
    # calm half-mast eyes and a small contented smile: awake, on shift
    p.arc(466, 530, 27, 3.3, 6.1, 12, gold)
    p.arc(558, 530, 27, 3.3, 6.1, 12, gold)
    p.circle(466, 522, 8, gold)
    p.circle(558, 522, 8, gold)
    p.arc(512, 556, 30, 0.35, math.pi - 0.35, 10, teal)
    p.circle(434, 566, 14, orange, alpha=0.85)
    p.circle(590, 566, 14, orange, alpha=0.85)
    for i in range(3):                                                 # status lights
        p.circle(478 + i * 34, 640, 10, [red, gold, teal][i])
    # antenna with a star tip, night-cap stripe across the helmet
    p.stroke(512, 430, 512, 372, 12, teal)
    p.star(512, 348, 30, gold)
    p.arc(512, 548, 128, math.pi * 1.18, math.pi * 1.82, 20, teal, ry=118)

    # ---- lettering on the navy band, stars at the sides ----
    arc_text(p, "NIGHT SHIFT", 512, 512, 390, 8.2, cream, bottom=False)
    arc_text(p, "AUTONOMOUS OPERATOR", 512, 512, 390, 6.3, gold, bottom=True)
    p.star(122, 512, 30, orange)
    p.star(902, 512, 30, orange)
    p.circle(122, 512, 9, cream)
    p.circle(902, 512, 9, cream)
    return p


def main():
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    candidates = ([os.path.join(env_dir, "entry.png")] if env_dir else []) + [
        "/output/entry.png", os.path.join(".", "entry.png")]
    last_err = None
    for path in candidates:
        try:
            size = draw().save(path)
        except OSError as err:      # e.g. /output not writable in the sandbox
            last_err = err
            continue
        print(f"wrote {path}: 1024x1024, {size} bytes")
        return
    raise last_err


if __name__ == "__main__":
    main()
