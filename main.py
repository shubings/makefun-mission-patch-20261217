"""Retro-futuristic mission patch for an autonomous night-shift AI operator.

High-contrast screen-print emblem drawn deterministically with PIL at 2x and
downscaled to 1024x1024. Curved lettering is set letter by letter so the
spelling stays crisp: NIGHT SHIFT / AUTONOMOUS OPERATOR / UNIT 1115.
Writes $MAKEFUN_OUTPUT_DIR/entry.png, else /output/entry.png, else ./entry.png.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

S = 2
W = H = 1024 * S
CX = CY = 512

NAVY = (16, 24, 54)
NAVY_D = (9, 13, 34)
CREAM = (248, 234, 200)
ORANGE = (242, 118, 46)
RED = (214, 64, 52)
TEAL = (62, 182, 176)
GOLD = (246, 190, 78)
INK = (10, 14, 30)


def sc(box):
    return [v * S for v in box]


def font(size):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(path, size * S)
        except OSError:
            continue
    return ImageFont.load_default()


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(8):
        a = math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.34
        pts.append(((cx + rad * math.cos(a)) * S, (cy - rad * math.sin(a)) * S))
    d.polygon(pts, fill=fill)


def arc_text(img, text, radius, center_deg, spread_deg, size, fill, flip=False):
    """Set text along a circular arc, one rotated letter at a time."""
    f = font(size)
    n = len(text)
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        t = 0.5 if n == 1 else i / (n - 1)
        ang = math.radians(center_deg + (t - 0.5) * spread_deg * (-1 if flip else 1))
        x = CX + radius * math.cos(ang)
        y = CY + radius * math.sin(ang)
        tile = Image.new("RGBA", (size * 2 * S, size * 2 * S), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        td.text((size * S, size * S), ch, font=f, fill=fill, anchor="mm")
        rot = -math.degrees(ang) - 90 if not flip else -math.degrees(ang) + 90
        tile = tile.rotate(rot, resample=Image.BICUBIC, expand=False)
        img.paste(tile, (int((x - size) * S), int((y - size) * S)), tile)


def draw():
    img = Image.new("RGB", (W, H), NAVY_D)
    d = ImageDraw.Draw(img, "RGBA")

    # faint background starfield + halftone dots outside the patch
    for i in range(90):
        x = (i * 173) % 1024
        y = (i * 311 + 57) % 1024
        if math.hypot(x - CX, y - CY) > 492:
            star(d, x, y, 5 + (i % 3) * 3, (120, 140, 190))

    # --- patch body: stitched cream border, orange ring, navy field ---
    d.ellipse(sc([CX - 486, CY - 486, CX + 486, CY + 486]), fill=CREAM)
    for i in range(72):  # stitch dashes around the rim
        a = 2 * math.pi * i / 72
        x1, y1 = CX + 462 * math.cos(a), CY + 462 * math.sin(a)
        x2, y2 = CX + 474 * math.cos(a + 0.035), CY + 474 * math.sin(a + 0.035)
        d.line([x1 * S, y1 * S, x2 * S, y2 * S], fill=RED, width=7 * S)
    d.ellipse(sc([CX - 448, CY - 448, CX + 448, CY + 448]), fill=ORANGE)
    d.ellipse(sc([CX - 356, CY - 356, CX + 356, CY + 356]), fill=NAVY)

    # retro sunburst rays behind the emblem
    for i in range(24):
        a = 2 * math.pi * i / 24
        if i % 2 == 0:
            pts = []
            for r, da in ((120, -0.055), (352, -0.028), (352, 0.028), (120, 0.055)):
                pts.append(((CX + r * math.cos(a + da)) * S,
                            (CY + r * math.sin(a + da)) * S))
            d.polygon(pts, fill=(30, 46, 92))

    # stars + crescent moon inside the field
    for x, y, r in ((300, 330, 17), (716, 316, 20), (262, 520, 13), (762, 540, 14),
                    (368, 252, 12), (656, 238, 13), (512, 210, 11)):
        star(d, x, y, r, GOLD)
    d.ellipse(sc([640, 238, 742, 340]), fill=GOLD)
    d.ellipse(sc([676, 222, 778, 324]), fill=NAVY)

    # horizon bands at the bottom of the field (retro stripes), clipped to
    # the inner circle so they never spill onto the lettering ring
    bands = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bands)
    for y, h, c in ((700, 36, TEAL), (736, 32, GOLD), (768, 32, ORANGE), (800, 80, RED)):
        bd.rectangle(sc([CX - 356, y, CX + 356, y + h]), fill=c)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse(sc([CX - 356, CY - 356, CX + 356, CY + 356]), fill=255)
    img.paste(bands, (0, 0), Image.composite(bands.split()[3], Image.new("L", (W, H), 0), mask))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse(sc([CX - 356, CY - 356, CX + 356, CY + 356]), outline=CREAM, width=8 * S)

    # --- central emblem: robot operator head with headset ---
    # shoulders / flight suit
    d.pieslice(sc([352, 560, 672, 880]), 180, 360, fill=TEAL, outline=INK, width=9 * S)
    d.polygon([(452 * S, 648 * S), (572 * S, 648 * S), (512 * S, 760 * S)], fill=CREAM)
    d.polygon([(486 * S, 672 * S), (538 * S, 672 * S), (512 * S, 760 * S)], fill=RED)
    # neck + head
    d.rectangle(sc([478, 576, 546, 650]), fill=(150, 160, 180), outline=INK, width=7 * S)
    d.rounded_rectangle(sc([372, 330, 652, 612]), 92 * S, fill=CREAM, outline=INK, width=11 * S)
    d.rounded_rectangle(sc([402, 386, 622, 566]), 64 * S, fill=NAVY)
    # single glowing cyclops eye + smaller status eye: unmistakably a machine
    d.ellipse(sc([438, 420, 538, 520]), fill=GOLD, outline=INK, width=8 * S)
    d.ellipse(sc([468, 450, 508, 490]), fill=INK)
    d.ellipse(sc([478, 458, 494, 474]), fill=(255, 255, 255))
    d.ellipse(sc([556, 448, 600, 492]), fill=TEAL, outline=INK, width=7 * S)
    d.ellipse(sc([570, 462, 586, 478]), fill=INK)
    # speaker grille mouth
    for i in range(4):
        x = 458 + i * 30
        d.rounded_rectangle(sc([x, 532, x + 16, 556]), 8 * S, fill=TEAL)
    # antenna with beacon
    d.line(sc([512, 330, 512, 262]), fill=INK, width=12 * S)
    d.ellipse(sc([486, 214, 538, 266]), fill=RED, outline=INK, width=7 * S)
    d.ellipse(sc([500, 226, 518, 244]), fill=(255, 220, 200))
    for r in (44, 70):  # broadcast arcs from the beacon
        d.arc(sc([512 - r, 240 - r, 512 + r, 240 + r]), 205, 335, fill=GOLD, width=8 * S)
    # headset: band over the head, ear cups, boom mic
    d.arc(sc([356, 306, 668, 600]), 180, 360, fill=ORANGE, width=30 * S)
    for side in (-1, 1):
        x = CX + side * 152
        d.rounded_rectangle(sc([x - 38, 452, x + 38, 556]), 30 * S,
                            fill=ORANGE, outline=INK, width=8 * S)
        d.ellipse(sc([x - 16, 488, x + 16, 520]), fill=NAVY)
    d.line(sc([664, 540, 606, 600]), fill=INK, width=13 * S)
    d.ellipse(sc([584, 584, 622, 622]), fill=RED, outline=INK, width=6 * S)

    # orbit swoosh sweeping around the head, with a satellite dot
    d.arc(sc([238, 330, 786, 700]), 196, 344, fill=GOLD, width=13 * S)
    d.ellipse(sc([742, 398, 782, 438]), fill=CREAM, outline=INK, width=6 * S)
    star(d, 762, 418, 13, RED)

    # --- lettering on the orange ring ---
    arc_text(img, "NIGHT SHIFT", 402, -90, 104, 74, NAVY_D)
    arc_text(img, "AUTONOMOUS OPERATOR", 402, 90, 128, 47, NAVY_D, flip=True)
    d = ImageDraw.Draw(img, "RGBA")
    star(d, 118, 512, 24, NAVY_D)
    star(d, 906, 512, 24, NAVY_D)
    # unit tab
    d.rounded_rectangle(sc([416, 788, 608, 844]), 16 * S, fill=NAVY_D, outline=CREAM, width=5 * S)
    d.text((512 * S, 817 * S), "UNIT 1115", font=font(33), fill=GOLD, anchor="mm")

    return img.resize((1024, 1024), Image.LANCZOS)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        draw().save(os.path.join(out_dir, "entry.png"), "PNG", optimize=True)
    except OSError:
        draw().save("entry.png", "PNG", optimize=True)


if __name__ == "__main__":
    main()
