#!/usr/bin/env python3
"""Caught Red-Pawed: a guilty dog at a ruined Christmas dinner.

Pure Python 3 standard library. Draws a flat vector-cartoon scene into a
pixel buffer (supersampled 2x, then box-downsampled) and encodes a
1024x1024 PNG by hand with zlib/struct. Deterministic: no randomness,
no clock, no network.
"""

import math
import os
import struct
import zlib

SS = 2                      # supersampling factor
W = H = 1024
SW = SH = W * SS

# Palette -----------------------------------------------------------------
GREEN = (17, 74, 50)
GREEN_DARK = (12, 56, 39)
GREEN_LIGHT = (31, 102, 70)
RED = (140, 24, 36)
RED_DARK = (108, 16, 28)
RED_BRIGHT = (205, 34, 44)
GOLD = (238, 183, 64)
GOLD_DARK = (196, 138, 34)
CREAM = (252, 240, 214)
TAN = (222, 166, 96)
TAN_LIGHT = (238, 192, 128)
BROWN = (74, 42, 24)        # outlines / dark brown
EAR = (96, 55, 30)
GRAVY = (110, 58, 24)
GRAVY_DARK = (84, 42, 18)
WHITE = (255, 255, 255)
BLACK = (28, 20, 16)
SILVER = (205, 213, 219)
SILVER_DARK = (150, 162, 172)
PALE_MEAT = (240, 214, 178)
SPROUT = (72, 150, 62)
SPROUT_DARK = (44, 112, 44)
GLASS = (196, 226, 232)

buf = bytearray(SW * SH * 3)


def _span(y, x0, x1, color):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0)
    x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x, y, w, h, color):
    x0, y0 = round(x * SS), round(y * SS)
    x1, y1 = round((x + w) * SS) - 1, round((y + h) * SS) - 1
    for yy in range(y0, y1 + 1):
        _span(yy, x0, x1, color)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry)
    for yy in range(y0, y1 + 1):
        t = (yy + 0.5 - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, int(cx - dx), int(cx + dx), color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def ellipse_o(cx, cy, rx, ry, color, outline=BROWN, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, outline)
    ellipse(cx, cy, rx, ry, color)


def polygon(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for yy in range(y0, y1 + 1):
        yc = yy + 0.5
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                xs.append(x1 + (yc - y1p) * (x2 - x1) / (y2p - y1p))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i]), int(xs[i + 1]), color)


def rot_ellipse_pts(cx, cy, rx, ry, deg, n=56):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    return pts


def rot_ellipse(cx, cy, rx, ry, deg, color):
    polygon(rot_ellipse_pts(cx, cy, rx, ry, deg), color)


def rot_ellipse_o(cx, cy, rx, ry, deg, color, outline=BROWN, ow=7):
    polygon(rot_ellipse_pts(cx, cy, rx + ow, ry + ow, deg), outline)
    polygon(rot_ellipse_pts(cx, cy, rx, ry, deg), color)


def line(p1, p2, width, color):
    x1, y1 = p1
    x2, y2 = p2
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(1.0, width * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def polyline(points, width, color, closed=False):
    pts = list(points) + ([points[0]] if closed else [])
    for a, b in zip(pts, pts[1:]):
        line(a, b, width, color)


def blob(cx, cy, r, color, seed=0):
    """Irregular splat made of overlapping circles (fixed offsets)."""
    offs = [(0, 0, 1.0), (-0.7, 0.25, 0.62), (0.72, 0.18, 0.58),
            (-0.35, -0.55, 0.55), (0.42, -0.5, 0.5), (0.05, 0.62, 0.55)]
    for i, (dx, dy, s) in enumerate(offs):
        if (i + seed) % 7 == 6:
            continue
        circle(cx + dx * r, cy + dy * r, r * s, color)


def pawprint(cx, cy, s, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)

    def place(dx, dy, rx, ry):
        rot_ellipse(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca,
                    rx, ry, deg, GRAVY_DARK)

    place(0, 6 * s, 17 * s, 13 * s)
    for dx, dy in ((-19, -8), (0, -15), (19, -8)):
        place(dx * s, dy * s, 7.5 * s, 10 * s)


# Tiny 5x7 bitmap font (only the letters the place card needs) ------------
FONT = {
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    " ": ["00000"] * 7,
}


def draw_text(text, cx, cy, px, py, color):
    char_w = 5 * px
    gap = px * 1.4
    total = len(text) * char_w + (len(text) - 1) * gap
    x = cx - total / 2
    y = cy - 7 * py / 2
    for ch in text:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    rect(x + col * px, y + row * py, px + 0.6, py + 0.6, color)
        x += char_w + gap


# Scene -------------------------------------------------------------------
def draw():
    # Wall
    rect(0, 0, W, H, GREEN)
    for x in (70, 330, 620, 880):                     # subtle wall panels
        rect(x, 90, 8, 520, GREEN_DARK)
    rect(0, 600, W, 10, GREEN_DARK)

    # String of warm lights: two sagging swags
    bulb_cols = [GOLD, RED_BRIGHT, CREAM, (255, 140, 66)]
    for swag, (x0, x1, ytop, sag) in enumerate(
            [(-20, 530, 26, 96), (494, 1044, 26, 96)]):
        pts = []
        for i in range(41):
            t = i / 40
            pts.append((x0 + (x1 - x0) * t,
                        ytop + sag * 4 * t * (1 - t)))
        polyline(pts, 5, GREEN_DARK)
        for i in range(9):
            t = (i + 0.5) / 9
            bx = x0 + (x1 - x0) * t
            by = ytop + sag * 4 * t * (1 - t)
            col = bulb_cols[(i + swag * 2) % len(bulb_cols)]
            circle(bx, by + 20, 30, GREEN_LIGHT)      # glow halo
            rect(bx - 5, by, 10, 12, BROWN)           # socket
            circle(bx, by + 26, 16, col)
            circle(bx - 5, by + 20, 5, WHITE)

    # Dog body behind the table (drawn before table front)
    ellipse_o(512, 640, 265, 235, TAN, ow=9)
    ellipse(512, 665, 150, 165, CREAM)                # cream chest

    # Ears: left flopped down, right flipped up
    rot_ellipse_o(282, 385, 78, 178, 16, EAR, ow=8)
    rot_ellipse(292, 405, 42, 128, 16, (128, 78, 44))
    rot_ellipse_o(776, 196, 62, 146, -52, EAR, ow=8)
    rot_ellipse(766, 208, 32, 104, -52, (128, 78, 44))

    # Head: ~46% of canvas width
    ellipse_o(512, 365, 238, 218, TAN, ow=9)
    ellipse(512, 300, 205, 150, TAN_LIGHT)            # forehead light patch

    # Crooked gold paper crown, tilted
    crown = [(388, 196), (398, 96), (458, 168), (512, 74), (566, 156),
             (632, 88), (640, 176), (516, 210)]
    polygon(crown, GOLD)
    polyline(crown, 8, BROWN, closed=True)
    line((392, 192), (638, 172), 7, GOLD_DARK)
    for jx, jy, jc in [(452, 182, RED_BRIGHT), (518, 176, SPROUT),
                       (584, 168, RED_BRIGHT)]:
        circle(jx, jy, 13, jc)
        circle(jx - 4, jy - 4, 4, WHITE)

    # Muzzle
    ellipse_o(512, 478, 152, 104, CREAM, ow=8)

    # Eyes: oversized, close together, pupils pushed hard sideways
    for ex in (452, 568):
        ellipse_o(ex, 322, 54, 70, WHITE, ow=8)
    for ex in (452, 568):
        circle(ex + 33, 316, 23, BLACK)               # pupil hard right
        circle(ex + 40, 307, 7, WHITE)

    # Raised, uneven eyebrows (feigned innocence)
    polyline([(398, 238), (438, 218), (492, 230)], 15, BROWN)
    polyline([(540, 252), (590, 240), (634, 258)], 15, BROWN)

    # Nose + cranberry stuck to its side
    ellipse_o(512, 434, 60, 43, BLACK, outline=BROWN, ow=5)
    ellipse(490, 420, 18, 10, (96, 84, 78))
    circle(574, 452, 21, RED_BRIGHT)
    circle(566, 444, 6, WHITE)
    line((574, 432), (582, 418), 5, SPROUT_DARK)

    # Gravy smeared asymmetrically on muzzle and chin
    blob(408, 492, 34, GRAVY, seed=1)
    blob(452, 548, 26, GRAVY, seed=3)
    blob(618, 512, 20, GRAVY, seed=2)
    line((452, 560), (450, 596), 15, GRAVY)           # drip
    circle(450, 602, 11, GRAVY)
    line((404, 516), (398, 546), 12, GRAVY_DARK)
    circle(397, 552, 9, GRAVY_DARK)

    # Tight, flat, slightly wavy mouth -- definitely not smiling
    mouth = [(428 + i * 7, 536 + 4 * math.sin(i * 1.15)) for i in range(25)]
    polyline(mouth, 9, BROWN)
    line((512, 478), (512, 530), 7, BROWN)

    # Table: dark-red cloth, lower ~35%
    rect(0, 668, W, H - 668, RED)
    rect(0, 668, W, 16, RED_DARK)                     # table edge
    for x in range(-40, W + 40, 92):                  # cloth stripes
        polygon([(x, 1024), (x + 34, 1024), (x + 74, 700), (x + 52, 700)],
                RED_DARK)
    rect(0, 684, W, 6, GOLD_DARK)                     # gold trim line

    # Gravy puddle spreading from the right toward the dog
    ellipse(782, 792, 168, 40, GRAVY)
    ellipse(700, 812, 96, 28, GRAVY_DARK)
    blob(640, 796, 22, GRAVY, seed=4)
    blob(905, 812, 26, GRAVY, seed=5)

    # Left: tilted silver platter with picked-clean turkey carcass
    rot_ellipse_o(178, 742, 172, 60, -7, SILVER, outline=BROWN, ow=7)
    rot_ellipse(178, 738, 138, 44, -7, SILVER_DARK)
    rot_ellipse_o(182, 700, 118, 72, -9, PALE_MEAT, ow=7)
    for i, rx in enumerate((86, 62, 38)):             # rib arcs
        pts = []
        for j in range(17):
            t = math.pi * (0.08 + 0.84 * j / 16)
            pts.append((182 + rx * math.cos(t) - 6 * i,
                        716 - 58 * math.sin(t) + 4 * i))
        polyline(pts, 8, (172, 118, 66))
    line((96, 664), (52, 612), 17, CREAM)             # drumstick bone
    circle(46, 606, 17, CREAM)
    circle(70, 600, 15, CREAM)
    polyline([(96, 664), (52, 612)], 5, (196, 150, 96))
    blob(252, 742, 20, GRAVY, seed=6)                 # gravy on platter
    for sx, sy in [(96, 742), (128, 758), (262, 724)]:  # stray sprouts
        circle(sx, sy, 17, SPROUT)
        circle(sx - 5, sy - 5, 6, SPROUT_DARK)

    # Right: overturned gravy boat
    rot_ellipse_o(868, 730, 104, 62, 24, WHITE, ow=7)
    rot_ellipse(848, 716, 66, 38, 24, (226, 232, 236))
    polyline([(940, 692), (990, 710), (980, 754), (936, 754)], 20, BROWN)
    polyline([(940, 692), (990, 710), (980, 754), (936, 754)], 11, WHITE)
    rot_ellipse(862, 722, 52, 30, 24, GRAVY)
    polygon([(778, 700), (726, 724), (782, 748)], WHITE)   # spout
    polyline([(778, 700), (726, 724), (782, 748)], 6, BROWN, closed=True)
    blob(800, 742, 24, GRAVY, seed=2)                 # spilling gravy

    # Sprouts and cranberries scattered on the right
    for sx, sy in [(712, 852), (752, 872), (700, 892), (940, 852),
                   (972, 884)]:
        circle(sx, sy, 19, SPROUT)
        circle(sx - 6, sy - 6, 7, SPROUT_DARK)
        line((sx, sy - 16), (sx + 3, sy - 28), 5, SPROUT_DARK)
    for cx, cy in [(668, 858), (806, 896), (918, 912), (646, 918),
                   (986, 812)]:
        circle(cx, cy, 14, RED_BRIGHT)
        circle(cx - 4, cy - 4, 4, WHITE)

    # Hidden drumstick behind the right paw (meat + bone poking out)
    rot_ellipse_o(764, 668, 74, 50, -24, (166, 94, 44), ow=7)
    line((818, 632), (872, 592), 18, CREAM)
    circle(880, 586, 18, CREAM)
    circle(856, 578, 15, CREAM)

    # Both front paws placed formally on the table edge
    for px in (322, 702):
        for tx in (-52, 0, 52):
            ellipse_o(px + tx, 664, 30, 26, TAN, ow=7)
        ellipse_o(px, 706, 98, 56, TAN, ow=8)
        ellipse(px, 722, 78, 38, TAN_LIGHT)
        for tx in (-38, 0, 38):                       # toe lines
            line((px + tx, 676), (px + tx, 700), 7, BROWN)

    # Gravy pawprints trailing across the cloth, turkey -> dog
    pawprint(252, 828, 1.15, -18)
    pawprint(302, 960, 1.1, 12)
    pawprint(512, 968, 1.15, 0)
    pawprint(722, 958, 1.1, -12)
    pawprint(770, 838, 1.0, 18)

    # Cracked plate, front left
    ellipse_o(158, 902, 126, 46, WHITE, ow=7)
    ellipse(158, 900, 92, 30, (226, 232, 236))
    polyline([(84, 884), (138, 900), (176, 890), (232, 908)], 6, BROWN)
    polyline([(138, 900), (150, 922)], 6, BROWN)
    blob(196, 896, 16, GRAVY, seed=3)

    # Overturned glass lying on its side, front right
    ellipse(905, 972, 96, 17, (150, 36, 44))          # spilt wine
    polygon([(838, 884), (838, 950), (946, 936), (946, 898)], GLASS)
    polyline([(838, 884), (838, 950), (946, 936), (946, 898)], 7, BROWN,
             closed=True)
    ellipse(838, 917, 15, 34, WHITE)                  # rim, facing left
    polyline(rot_ellipse_pts(838, 917, 15, 34, 0), 6, BROWN, closed=True)
    ellipse(838, 917, 8, 24, GLASS)
    line((862, 900), (928, 908), 9, WHITE)            # highlight

    # Fallen red candle, front left, flame out
    polygon([(52, 966), (196, 952), (202, 990), (58, 1004)], RED_BRIGHT)
    polyline([(52, 966), (196, 952), (202, 990), (58, 1004)], 7, BROWN,
             closed=True)
    ellipse(54, 985, 10, 19, (240, 120, 120))         # wax end
    line((70, 972), (186, 960), 8, (240, 120, 120))   # wax highlight
    line((200, 970), (220, 962), 6, BLACK)            # wick
    polyline([(222, 960), (210, 942), (226, 928)], 6,
             SILVER_DARK)                             # smoke curl

    # Cream tent place card: the only text in the picture
    card = [(318, 806), (706, 806), (738, 928), (286, 928)]
    polygon(card, CREAM)
    polyline(card, 9, BROWN, closed=True)
    line((318, 806), (706, 806), 7, GOLD_DARK)        # folded top edge
    # shadow under card
    rect(306, 928, 412, 10, RED_DARK)
    draw_text("GOOD BOY", 512, 868, 8.2, 10.5, BROWN)


# PNG encoding ------------------------------------------------------------
def downsample():
    out = bytearray(W * H * 3)
    stride = SW * 3
    for y in range(H):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1]
                          + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2]
                          + buf[i1 + 5]) >> 2
    return out


def encode_png(pixels):
    raw = bytearray()
    row = W * 3
    for y in range(H):
        raw.append(0)                                 # filter: none
        raw += pixels[y * row:(y + 1) * row]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    png = encode_png(downsample())
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        with open(path, "wb") as fh:
            fh.write(png)
    except OSError:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "entry.png")
        with open(path, "wb") as fh:
            fh.write(png)
    os.chmod(path, 0o644)
    print("wrote %s (%d bytes)" % (path, len(png)))


if __name__ == "__main__":
    main()
