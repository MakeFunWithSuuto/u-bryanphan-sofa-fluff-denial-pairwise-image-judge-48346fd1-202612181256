"""The scene: a golden retriever sits in a blizzard of cushion stuffing and denies everything."""
import math
import random

from font import glyph_strokes, text_width
from raster import ellipse, spline

OUT = (68, 38, 24)
GOLD = (240, 182, 72)
GOLD_DARK = (208, 138, 46)
CREAM = (250, 225, 172)
TEAL = (62, 132, 142)
TEAL_DARK = (44, 102, 114)
TEAL_LIGHT = (88, 160, 168)
RED = (214, 76, 66)
RED_DARK = (150, 40, 42)
WHITE = (255, 255, 255)
SHADE = (222, 226, 242)
PUFF_LINE = (150, 150, 176)


def mirror(pts):
    return [(1024 - x, y) for x, y in pts]


def rotate(pts, cx, cy, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def rrect(x0, y0, x1, y1, r, n=6):
    pts = []
    for (cx, cy, a0) in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def zig(cx, cy, rx, ry, n, depth, rot=0.0):
    """A furry outline: an ellipse whose points alternate in and out."""
    pts = []
    for i in range(n):
        k = 1.0 + depth * (1 if i % 2 else -0.4)
        a = 2 * math.pi * i / n
        x, y = rx * k * math.cos(a), ry * k * math.sin(a)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    return pts


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(y0, y1, top, bottom):
    return lambda y: lerp(top, bottom, min(max((y - y0) / (y1 - y0), 0.0), 1.0))


def puff(c, x, y, r, rng, lines=True):
    """A lump of stuffing: a union of circles with an outline, a lavender shadow and a white top."""
    blobs = []
    for i in range(rng.randint(5, 7)):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.15, 0.7) * r
        blobs.append((x + d * math.cos(a), y + d * math.sin(a) * 0.8, r * rng.uniform(0.42, 0.62)))
    blobs.append((x, y, r * 0.6))
    if lines:
        for bx, by, br in blobs:
            c.disc(bx, by, br + 3.5, br + 3.5, PUFF_LINE)
    for bx, by, br in blobs:
        c.disc(bx, by, br, br, SHADE)
    for bx, by, br in blobs:
        c.disc(bx - br * 0.08, by - br * 0.14, br * 0.88, br * 0.86, WHITE)


def background(c):
    c.fill([[(0, 0), (1024, 0), (1024, 1024), (0, 1024)]], gradient(0, 820, (253, 232, 200), (243, 200, 164)))
    c.fill([[(0, 790), (1024, 790), (1024, 1024), (0, 1024)]], gradient(790, 1024, (186, 126, 80), (150, 98, 62)))
    for y in (830, 880, 940, 1000):
        c.line([(0, y), (1024, y)], 3, (128, 80, 50), 0.55)
    for y, xs in ((830, (140, 520, 900)), (880, (60, 340, 700)), (940, (230, 610, 960)), (1000, (110, 450, 800))):
        for x in xs:
            c.line([(x, y), (x - 6, y + 50)], 3, (128, 80, 50), 0.55)
    c.shape(rrect(0, 782, 1024, 812, 4), (255, 244, 224), OUT, 5)


def sofa(c):
    c.shape(rrect(70, 320, 954, 780, 70), TEAL, OUT, 7)
    for x0 in (150, 524):
        c.shape(rrect(x0, 350, x0 + 350, 620, 44), TEAL_LIGHT, OUT, 6)
        c.line([(x0 + 40, 400), (x0 + 310, 400)], 4, TEAL, 0.6)
    c.shape(rrect(190, 640, 834, 800, 44), TEAL, OUT, 6)
    c.line([(512, 650), (512, 790)], 5, OUT, 0.5)
    c.shape(rrect(24, 420, 204, 840, 74), TEAL_DARK, OUT, 7)
    c.shape(mirror(rrect(24, 420, 204, 840, 74)), TEAL_DARK, OUT, 7)
    for x in (78, 120, 840, 880):
        c.shape(rrect(x, 836, x + 38, 880, 8), (124, 78, 44), OUT, 5)


def wall_frame(c, rng):
    frame = rotate(rrect(64, 86, 292, 252, 10), 178, 169, -0.09)
    c.shape(frame, (128, 80, 46), OUT, 6)
    c.shape(rotate(rrect(84, 106, 272, 232, 6), 178, 169, -0.09), (252, 246, 228), OUT, 4)
    for text, x0, y0, unit in (("GOOD", 104, 118, 6), ("BOY", 126, 172, 6)):
        wd = text_width(text, unit, 9)
        x0 = 178 - wd / 2
        for stroke in glyph_strokes(text, x0, y0, unit, 9):
            c.line(rotate(stroke, 178, 169, -0.09), 5, OUT)
    puff(c, 270, 100, 24, rng)


def burst(c):
    spikes = []
    for i in range(44):
        r = 505 if i % 2 == 0 else 370
        a = 2 * math.pi * i / 44
        spikes.append((512 + r * math.cos(a), 590 + r * 0.95 * math.sin(a)))
    c.fill([spikes], (255, 250, 228), 0.28)
    inner = [(512 + 0.62 * (x - 512), 590 + 0.62 * (y - 590)) for x, y in spikes]
    c.fill([inner], (255, 252, 240), 0.3)


def shadow(c):
    c.disc(512, 905, 360, 50, (84, 48, 28), 0.32)
    c.disc(512, 905, 290, 34, (84, 48, 28), 0.28)


def tail(c):
    c.shape(zig(822, 822, 62, 150, 44, 0.035, 0.95), GOLD, OUT, 7)
    c.shape(zig(832, 806, 30, 104, 34, 0.035, 0.95), (246, 206, 130), OUT, 4)


def body(c):
    for sx in (1, -1):
        c.shape(ellipse(512 - sx * 137, 808, 112, 96, 0.35 * sx), GOLD_DARK, OUT, 6)
    torso = [(410, 530), (352, 600), (326, 720), (316, 820), (350, 884), (512, 902),
             (674, 884), (708, 820), (698, 720), (672, 600), (614, 530)]
    c.shape(spline(torso, True, 8), GOLD, OUT, 7)
    for sx, shade_x in ((1, 346), (-1, 678)):
        c.disc(shade_x, 740, 26, 120, GOLD_DARK, 0.55, 0.05 * sx)
    c.disc(512, 566, 140, 30, GOLD_DARK, 0.5)
    c.shape(zig(512, 700, 106, 156, 30, 0.07), (249, 218, 150), OUT, 5)
    for sx in (1, -1):
        leg = [(446, 640), (494, 640), (500, 800), (506, 884), (438, 886), (442, 800)]
        leg = leg if sx == 1 else mirror(leg)
        c.shape(spline(leg, True, 6), (233, 170, 72), OUT, 6)
        px = 470 if sx == 1 else 554
        c.shape(ellipse(px, 896, 60, 33), (238, 180, 84), OUT, 6)
        for tx in (-18, 4, 26):
            c.line([(px + tx, 882), (px + tx - 2, 912)], 4, OUT)
        hx = 340 if sx == 1 else 684
        c.shape(ellipse(hx, 890, 66, 33), (238, 180, 84), OUT, 6)
        for tx in (-22, 0, 22):
            c.line([(hx + tx, 876), (hx + tx - 2, 908)], 4, OUT)


def collar(c):
    arc = spline([(398, 548), (450, 586), (512, 598), (574, 586), (626, 548)], False, 8)
    c.stroke(arc, 34, OUT)
    c.stroke(arc, 22, RED)
    c.shape(ellipse(512, 626, 24, 24), (255, 218, 82), OUT, 5)
    c.line([(504, 622), (520, 622)], 4, OUT)


def head(c):
    c.shape(zig(512, 394, 158, 152, 46, 0.032), GOLD, OUT, 7)
    for sx in (1, -1):
        ear = zig(356, 398, 48, 130, 30, 0.045, 0.1)
        ear = ear if sx == 1 else mirror(ear)
        c.shape(ear, GOLD_DARK, OUT, 7)
    muzzle = [(512, 384), (560, 394), (590, 430), (588, 490), (568, 540), (512, 558),
              (456, 540), (436, 490), (434, 430), (464, 394)]
    c.shape(spline(muzzle, True, 7), CREAM, OUT, 6)
    for sx in (1, -1):
        ex = 456 if sx == 1 else 568
        c.shape(ellipse(ex, 354, 31, 35), (50, 30, 22), OUT, 5)
        c.disc(ex - 7, 358, 9, 10, WHITE)
        c.disc(ex + 10, 372, 4, 4, WHITE, 0.9)
        arc = [math.pi + math.pi * i / 12 for i in range(13)]
        c.shape([(ex + 34 * math.cos(a), 360 + 43 * math.sin(a)) for a in arc], GOLD, OUT, 5)
        brow = [(ex - 30, 300), (ex, 280), (ex + 30, 296)]
        c.stroke(spline(brow, False, 6), 7, (160, 100, 32))
    nose = [(474, 404), (550, 404), (556, 420), (528, 446), (512, 450), (496, 446), (468, 420)]
    c.shape(spline(nose, True, 6), (44, 28, 28), OUT, 4)
    c.disc(494, 413, 14, 6, WHITE, 0.75)
    c.stroke([(512, 450), (512, 474)], 5, OUT)
    c.stroke(spline([(512, 474), (492, 494), (460, 488)], False, 6), 6, OUT)
    c.stroke(spline([(512, 474), (534, 496), (572, 484)], False, 6), 6, OUT)
    c.stroke(spline([(562, 490), (572, 484), (578, 472)], False, 4), 5, OUT)
    scrap = [(558, 496), (596, 500), (606, 540), (594, 556), (584, 542), (572, 558), (562, 540), (552, 548)]
    c.shape(scrap, RED, OUT, 4)
    c.line([(566, 508), (594, 512)], 3, (255, 170, 140))
    c.line([(570, 522), (598, 526)], 3, RED_DARK)


def halo(c):
    ring = ellipse(512, 214, 74, 18, -0.06)
    c.stroke(ring, 18, OUT, closed=True)
    c.stroke(ring, 10, (255, 226, 96), closed=True)


def fluff_on_dog(c, rng):
    puff(c, 552, 256, 26, rng)
    puff(c, 346, 410, 26, rng)
    puff(c, 700, 440, 28, rng)
    puff(c, 392, 526, 20, rng)
    puff(c, 538, 424, 11, rng)
    puff(c, 470, 536, 15, rng)
    puff(c, 706, 832, 40, rng)
    puff(c, 330, 860, 30, rng)


def carcass(c, rng):
    def at(pts):
        return [(x + 36, y - 6) for x, y in pts]
    top = spline(at([(56, 930), (200, 884), (370, 896), (448, 950), (420, 1004), (290, 1022), (130, 1020), (58, 984)]), True, 7)
    c.shape(top, RED, OUT, 7)
    c.stroke(spline(at([(80, 936), (200, 900), (360, 910), (430, 952)]), False, 8), 9, (255, 160, 130))
    c.stroke(spline(at([(80, 982), (140, 1004), (290, 1006), (410, 984)]), False, 8), 9, RED_DARK)
    c.shape(zig(286, 938, 104, 30, 20, 0.17, 0.08), (96, 28, 34), OUT, 5)
    for bx, by in at([(120, 968), (380, 972)]):
        c.disc(bx, by, 10, 10, (255, 210, 72))
        c.stroke(ellipse(bx, by, 10, 10, n=12), 3, OUT, closed=True)
    c.shape(ellipse(118, 998, 14, 22, 0.3), (255, 208, 70), OUT, 4)
    for (x, y, r) in ((212, 906, 38), (366, 902, 40), (286, 878, 52), (248, 842, 42), (336, 836, 46), (290, 794, 38)):
        puff(c, x, y, r, rng)


def pile(c, rng, spots):
    for (x, y, r) in spots:
        puff(c, x, y, r, rng)


def shreds(c, rng):
    for (x, y, a) in ((140, 850, 0.4), (700, 975, -0.5), (880, 930, 0.9), (560, 985, 0.2), (440, 960, 2.4), (808, 560, 1.1)):
        w, h = rng.randint(34, 52), rng.randint(10, 16)
        s = rotate([(x - w, y - h), (x + w, y - h * 0.4), (x + w * 0.8, y + h), (x - w, y + h * 0.5)], x, y, a)
        c.shape(s, RED, OUT, 4)


def bubble(c):
    box = rrect(546, 48, 992, 252, 44)
    c.stroke(box, 9, OUT, closed=True)
    c.fill([box], WHITE)
    c.fill([[(650, 250), (712, 250), (626, 338)]], WHITE)
    c.fill([[(657, 236), (705, 236), (705, 259), (657, 259)]], WHITE)
    c.stroke([(650, 252), (626, 338), (712, 252)], 9, OUT)
    unit = 9.5
    y = 78
    for text in ("WHAT", "CUSHION?"):
        x = 769 - text_width(text, unit, 12) / 2
        for stroke in glyph_strokes(text, x, y, unit, 12):
            c.line(stroke, 9, OUT)
        y += 6 * unit + 22


def flying(c, rng):
    spots = [(120, 380, 34), (210, 520, 24), (80, 640, 30), (300, 220, 22), (420, 120, 20), (60, 300, 16),
             (860, 330, 26), (950, 470, 32), (820, 640, 22), (760, 210, 18), (930, 650, 20), (610, 330, 14),
             (240, 330, 18), (130, 760, 24), (900, 780, 28), (370, 640, 12), (690, 640, 12), (480, 80, 14)]
    for (x, y, r) in spots:
        puff(c, x, y, r, rng)
    for _ in range(34):
        x, y = rng.uniform(30, 1000), rng.uniform(30, 900)
        if (540 < x < 1000 and y < 260) or (330 < x < 700 and 220 < y < 570):
            continue
        r = rng.uniform(3.5, 7)
        c.disc(x, y, r + 1.5, r + 1.5, PUFF_LINE)
        c.disc(x, y, r, r, WHITE)


def note(c, x, y, double):
    """A whistled music note: an oval head, a stem and a flag (two heads and a beam when double)."""
    heads = [(x, y)] + ([(x + 46, y - 10)] if double else [])
    for hx, hy in heads:
        c.shape(ellipse(hx, hy, 15, 11, -0.4), OUT, OUT, 2)
        c.line([(hx + 13, hy - 4), (hx + 13, hy - 58)], 6, OUT)
    if double:
        c.fill([[(x + 13, y - 62), (x + 59, y - 72), (x + 59, y - 56), (x + 13, y - 46)]], OUT)
    else:
        c.stroke(spline([(x + 13, y - 58), (x + 36, y - 44), (x + 34, y - 24)], False, 6), 6, OUT)


def sparkle(c, x, y, r):
    star = []
    for i in range(8):
        k = r if i % 2 == 0 else r * 0.3
        a = math.pi * i / 4
        star.append((x + k * math.cos(a), y + k * math.sin(a)))
    c.shape(star, (255, 232, 110), OUT, 3)


def paint(c):
    rng = random.Random(7)
    background(c)
    wall_frame(c, rng)
    sofa(c)
    burst(c)
    shadow(c)
    tail(c)
    pile(c, rng, [(160, 800, 60), (300, 770, 50), (700, 770, 52), (860, 810, 62), (210, 850, 60)])
    body(c)
    collar(c)
    head(c)
    halo(c)
    fluff_on_dog(c, rng)
    carcass(c, rng)
    pile(c, rng, [(500, 968, 62), (610, 976, 68), (724, 950, 58), (836, 982, 72), (930, 906, 52)])
    shreds(c, rng)
    flying(c, rng)
    note(c, 196, 520, True)
    note(c, 120, 436, False)
    sparkle(c, 396, 196, 24)
    sparkle(c, 640, 196, 18)
    bubble(c)
