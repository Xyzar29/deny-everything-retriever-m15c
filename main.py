#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded cushion, total innocence.

Pure-stdlib raster cartoon. Drawn at 2x and box-downsampled to a
1024x1024 PNG written to $MAKEFUN_OUTPUT_DIR/entry.png (or /output).
"""
import math
import os
import struct
import zlib

S = 2                 # supersample factor
W = H = 1024 * S
px = bytearray(W * H * 3)

# palette
INK    = (38, 28, 34)
WALL   = (18, 92, 99)
WALL_D = (13, 74, 82)
FLOOR  = (94, 58, 40)
FLOOR_D= (74, 44, 30)
RUG    = (196, 84, 60)
RUG_D  = (165, 64, 46)
SOFA   = (178, 52, 52)
SOFA_D = (140, 36, 42)
SOFA_L = (205, 76, 66)
GOLD   = (232, 163, 61)
GOLD_D = (199, 120, 38)
GOLD_L = (247, 197, 106)
CREAM  = (252, 231, 188)
FLUFF  = (255, 252, 244)
FLUFF_S= (226, 222, 208)
WHITE  = (255, 255, 255)
CAT    = (44, 42, 58)
PINK   = (240, 140, 140)
TEAL_L = (64, 150, 150)


def _set(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def hline(x0, x1, y, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def poly(pts, c):
    """Scanline polygon fill. pts in final-image coordinates."""
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)))
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]; x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(xs[i], xs[i + 1], y, c)


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    if rot == 0.0:
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            t = ((yy / S - cy) / ry) ** 2
            if t >= 1:
                continue
            dx = rx * math.sqrt(1 - t)
            hline((cx - dx) * S, (cx + dx) * S, yy, c)
    else:
        pts = []
        ca, sa = math.cos(rot), math.sin(rot)
        for i in range(48):
            a = 2 * math.pi * i / 48
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        poly(pts, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def capsule(x1, y1, x2, y2, w, c):
    """Thick round-capped line."""
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], c)
    circle(x1, y1, w / 2, c)
    circle(x2, y2, w / 2, c)


def path(pts, w, c, close=False):
    seq = list(pts) + ([pts[0]] if close else [])
    for a, b in zip(seq, seq[1:]):
        capsule(a[0], a[1], b[0], b[1], w, c)


def bez(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def blob(cx, cy, r, c, seed=0):
    """Cloud/fluff blob: ring of overlapping circles."""
    circle(cx, cy, r * 0.72, c)
    for i in range(7):
        a = 2 * math.pi * i / 7 + seed
        rr = r * (0.42 + 0.13 * math.sin(seed * 3 + i * 2.1))
        circle(cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.5, rr, c)


def rrect(x0, y0, x1, y1, r, c):
    poly([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
          (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)], c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def outline_rrect(x0, y0, x1, y1, r, w, c):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(9):
            a = math.radians(a0 + i * 11.25)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    path(pts, w, c, close=True)


# ---- hand-lettered stroke font (unit box, y down) ----
FONT = {
    'A': [[(0, 1), (.5, 0), (1, 1)], [(.22, .62), (.78, .62)]],
    'C': [[(.95, .22), (.6, .02), (.25, .08), (0, .35), (0, .68),
           (.25, .95), (.62, 1), (.95, .8)]],
    'E': [[(.9, 0), (0, 0), (0, 1), (.9, 1)], [(0, .5), (.72, .5)]],
    'G': [[(.95, .25), (.62, .02), (.25, .08), (0, .35), (0, .68),
           (.28, .96), (.68, 1), (1, .82), (1, .55), (.55, .55)]],
    'H': [[(0, 0), (0, 1)], [(1, 0), (1, 1)], [(0, .5), (1, .5)]],
    'I': [[(.5, 0), (.5, 1)], [(.15, 0), (.85, 0)], [(.15, 1), (.85, 1)]],
    'K': [[(0, 0), (0, 1)], [(.9, 0), (.08, .52), (.95, 1)]],
    'L': [[(0, 0), (0, 1), (.9, 1)]],
    'N': [[(0, 1), (0, 0), (1, 1), (1, 0)]],
    'O': [[(.5, 0), (.88, .1), (1, .4), (1, .62), (.86, .92), (.5, 1),
           (.14, .92), (0, .62), (0, .4), (.12, .1), (.5, 0)]],
    'R': [[(0, 1), (0, 0), (.68, 0), (.95, .18), (.95, .4), (.68, .55),
           (0, .55)], [(.5, .55), (1, 1)]],
    'S': [[(.92, .18), (.6, 0), (.22, .06), (.02, .3), (.18, .5),
           (.78, .58), (.98, .76), (.8, .98), (.38, 1), (.05, .84)]],
    'T': [[(0, 0), (1, 0)], [(.5, 0), (.5, 1)]],
    'W': [[(0, 0), (.2, 1), (.5, .3), (.8, 1), (1, 0)]],
    '.': [[(.5, .86), (.52, .88)]],
    ' ': [],
}


def text(s, cx, y, size, c, w=None):
    w = w or size * 0.17
    adv = size * 0.78
    total = adv * len(s) - size * 0.18
    x = cx - total / 2
    for ch in s:
        for stroke in FONT.get(ch, []):
            path([(x + a * size * 0.6, y + b * size) for a, b in stroke], w, c)
        x += adv


def spring(x, y, dx, dy, turns=4, amp=16, c=INK):
    pts = []
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln, dx / ln
    for i in range(41):
        t = i / 40
        off = math.sin(t * turns * 2 * math.pi) * amp * (0.4 + 0.6 * t)
        pts.append((x + dx * t + nx * off, y + dy * t + ny * off))
    path(pts, 7, c)


def ellipse_outline(cx, cy, rx, ry, w, c, rot=0.0):
    pts = []
    ca, sa = math.cos(rot), math.sin(rot)
    for i in range(56):
        a = 2 * math.pi * i / 56
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    path(pts, w, c, close=True)


def paw_print(cx, cy, r, c, rot=0.0):
    ellipse(cx, cy, r, r * 0.82, c, rot)
    for a in (-0.9, -0.3, 0.3, 0.9):
        ellipse(cx + math.sin(a + rot) * r * 1.25,
                cy - math.cos(a + rot) * r * 1.15, r * 0.42, r * 0.55, c, rot + a)


def draw():
    # ---- room ----
    poly([(0, 0), (1024, 0), (1024, 1024), (0, 1024)], WALL)
    for x in range(64, 1024, 128):                     # wallpaper stripes
        poly([(x, 0), (x + 34, 0), (x + 34, 806), (x, 806)], WALL_D)
    poly([(0, 806), (1024, 806), (1024, 1024), (0, 1024)], FLOOR)
    for y in (852, 902, 956):
        capsule(0, y, 1024, y, 5, FLOOR_D)
    ellipse(512, 940, 470, 96, RUG)
    ellipse(512, 940, 398, 74, RUG_D)
    ellipse(512, 940, 330, 56, RUG)

    # crooked picture, knocked sideways by the blast
    pic = [(796, 238), (948, 206), (972, 330), (820, 364)]
    poly(pic, INK)
    poly([(812, 250), (936, 224), (954, 320), (830, 348)], CREAM)
    circle(918, 262, 20, GOLD)                          # tiny sun in picture
    poly([(824, 344), (884, 282), (922, 322), (952, 296), (954, 320),
          (830, 348)], TEAL_L)
    # ---- cat: unimpressed witness peeking over the sofa back ----
    path(bez((262, 430), (318, 410), (322, 330), (288, 300)), 22, CAT)  # tail
    capsule(282, 306, 296, 292, 22, FLUFF)
    ellipse(212, 368, 70, 62, CAT)
    poly([(158, 336), (148, 272), (204, 314)], CAT)     # ears
    poly([(262, 334), (284, 276), (224, 312)], CAT)
    poly([(166, 324), (160, 290), (190, 314)], PINK)
    poly([(256, 322), (268, 292), (240, 314)], PINK)
    capsule(172, 368, 198, 368, 8, FLUFF)               # flat unimpressed eyes
    capsule(226, 368, 252, 368, 8, FLUFF)
    poly([(206, 388), (220, 388), (213, 397)], PINK)
    path(bez((213, 399), (206, 410), (194, 410), (187, 403)), 5, FLUFF)
    path(bez((213, 399), (220, 410), (232, 410), (239, 403)), 5, FLUFF)
    for sx, sy, ex, ey in ((158, 390, 112, 380), (158, 403, 114, 406),
                           (268, 390, 314, 380), (268, 403, 312, 406)):
        capsule(sx, sy, ex, ey, 4, FLUFF)
    ellipse(176, 428, 30, 20, CAT)                      # paws hooked over back
    ellipse(252, 428, 30, 20, CAT)
    for cx in (176, 252):
        for dx in (-12, 0, 12):
            capsule(cx + dx, 416, cx + dx, 434, 5, FLUFF_S)

    # ---- sofa ----
    rrect(128, 392, 896, 700, 64, SOFA_D)               # back
    rrect(150, 412, 874, 684, 52, SOFA)
    rrect(168, 432, 404, 668, 40, SOFA_L)               # left back cushion
    rrect(620, 432, 856, 668, 40, SOFA_L)               # right back cushion
    # jagged burst seams cracking across the side cushions
    path([(196, 470), (248, 512), (228, 548), (286, 584), (262, 630)],
         8, SOFA_D)
    path([(828, 470), (776, 512), (796, 548), (738, 584), (762, 630)],
         8, SOFA_D)
    blob(246, 520, 26, FLUFF, seed=61)
    blob(778, 520, 26, FLUFF, seed=62)
    path([(168, 432), (404, 432), (404, 668), (168, 668)], 6, SOFA_D)
    # centre back cushion: burst open, fabric flaps
    poly([(420, 436), (604, 436), (604, 668), (420, 668)], SOFA_D)
    poly([(420, 436), (512, 560), (420, 668)], SOFA_L)
    poly([(604, 436), (512, 560), (604, 668)], SOFA_L)
    poly([(420, 436), (604, 436), (512, 560)], (160, 44, 48))
    # arms
    rrect(72, 520, 226, 856, 56, SOFA_D)
    rrect(798, 520, 952, 856, 56, SOFA_D)
    ellipse(149, 548, 72, 40, SOFA_L)
    ellipse(875, 548, 72, 40, SOFA_L)
    # seat base
    rrect(150, 668, 874, 856, 36, SOFA)
    poly([(150, 806), (874, 806), (874, 856), (150, 856)], SOFA_D)
    for x in (196, 792):                                # legs
        poly([(x, 852), (x + 34, 852), (x + 26, 902), (x + 8, 902)], INK)
    # intact side seat cushions, centre one detonated
    rrect(196, 648, 398, 768, 30, SOFA_L)
    rrect(626, 648, 828, 768, 30, SOFA_L)
    poly([(404, 652), (620, 652), (620, 772), (404, 772)], SOFA_D)
    poly([(404, 652), (478, 716), (404, 772)], SOFA_L)  # torn flaps
    poly([(620, 652), (546, 716), (620, 772)], SOFA_L)
    poly([(404, 772), (512, 700), (620, 772)], (160, 44, 48))
    for x, y in ((430, 690), (594, 690), (512, 752)):   # chewed holes
        blob(x, y, 26, FLUFF, seed=x)

    # ---- fluff explosion behind / around the dog ----
    for cx, cy, r, sd in ((330, 560, 92, 1), (694, 556, 96, 2),
                           (512, 470, 110, 3), (262, 680, 84, 4),
                           (762, 682, 88, 5), (512, 712, 120, 6),
                           (392, 636, 86, 7), (636, 632, 86, 8)):
        blob(cx, cy, r, FLUFF_S, seed=sd)
    for cx, cy, r, sd in ((330, 548, 84, 1), (694, 544, 88, 2),
                           (512, 456, 100, 3), (262, 668, 76, 4),
                           (762, 670, 80, 5), (512, 698, 110, 6)):
        blob(cx, cy, r, FLUFF, seed=sd)
    spring(360, 724, -128, -96, turns=4, amp=20)        # escaped springs
    spring(664, 718, 132, -104, turns=4, amp=20)
    spring(300, 780, -84, 44, turns=3, amp=16)
    spring(724, 782, 92, 40, turns=3, amp=16)
    # torn cushion fabric flaps flung out either side of the dog
    poly([(398, 640), (300, 596), (330, 690), (268, 716), (392, 756)], SOFA_L)
    path([(398, 640), (300, 596), (330, 690), (268, 716), (392, 756)],
         7, SOFA_D)
    poly([(626, 640), (724, 596), (694, 690), (756, 716), (632, 756)], SOFA_L)
    path([(626, 640), (724, 596), (694, 690), (756, 716), (632, 756)],
         7, SOFA_D)
    blob(322, 656, 34, FLUFF, seed=51)                  # stuffing spilling out
    blob(702, 656, 34, FLUFF, seed=52)
    # chewed corner of the right seat cushion
    blob(806, 700, 40, FLUFF, seed=53)
    poly([(828, 648), (828, 716), (788, 682)], SOFA_D)

    # ---- tail, wagging hard enough to blur ----
    for off, c in ((34, GOLD_L), (0, GOLD)):
        path(bez((648, 760), (790, 780 - off), (856, 700 - off),
                 (838, 606 - off)), 46, c)
    ellipse(840, 592, 30, 52, GOLD_L, rot=0.35)
    ellipse(846, 566, 20, 34, CREAM, rot=0.35)
    for r in (58, 88):                                  # wag arcs
        pts = [(838 + r * math.cos(math.radians(a)),
                600 + r * math.sin(math.radians(a)))
               for a in range(-70, 45, 8)]
        path(pts, 8, CREAM)

    # ---- dog body: sitting proudly, chest out ----
    ellipse(372, 742, 104, 118, GOLD_D, rot=0.35)       # haunches
    ellipse(652, 742, 104, 118, GOLD_D, rot=-0.35)
    poly(bez((404, 520), (368, 660), (392, 800), (452, 838)) +
         bez((572, 838), (632, 800), (656, 660), (620, 520))[::-1] +
         [(620, 520), (404, 520)], GOLD)
    ellipse(512, 668, 96, 168, CREAM)                   # chest bib
    ellipse(512, 640, 66, 128, FLUFF)
    # hind paws planted forward, on the evidence
    for cx in (352, 672):
        ellipse(cx, 850, 76, 38, GOLD)
        ellipse(cx, 842, 64, 30, GOLD_L)
        for dx in (-34, 0, 34):
            capsule(cx + dx, 826, cx + dx, 854, 7, GOLD_D)
    # left front leg down, paw proprietorially on the torn cushion
    path(bez((438, 620), (420, 712), (424, 776), (438, 812)), 62, GOLD)
    ellipse(442, 822, 58, 34, GOLD_L)
    for dx in (-30, 0, 30):
        capsule(442 + dx, 806, 442 + dx, 834, 7, GOLD_D)
    blob(442, 800, 30, FLUFF, seed=9)                   # fluff under paw
    # right front leg raised: the universal "stop, I deny it" paw
    path(bez((592, 612), (668, 600), (706, 560), (718, 512)), 60, GOLD)
    ellipse(726, 468, 62, 76, GOLD, rot=0.18)           # raised paw
    ellipse_outline(726, 468, 62, 76, 7, GOLD_D, rot=0.18)
    ellipse(726, 462, 48, 62, GOLD_L, rot=0.18)
    ellipse(726, 492, 27, 21, PINK)                     # pads
    for dx, dy in ((-34, 436), (-12, 420), (14, 420), (36, 438)):
        ellipse(726 + dx, dy, 13, 17, PINK)
    blob(690, 540, 26, FLUFF, seed=11)                  # fluff on wrist

    # collar + tag
    path(bez((424, 522), (470, 566), (554, 566), (600, 522)), 30, (34, 120, 160))
    circle(512, 574, 24, (244, 196, 66))
    circle(512, 574, 24, (244, 196, 66))
    path([(512, 560), (512, 588)], 6, GOLD_D)
    circle(512, 574, 7, GOLD_D)

    # ---- head: chin up, eyes anywhere but at you ----
    ellipse(386, 392, 62, 118, GOLD_D, rot=0.28)        # ears
    ellipse(638, 392, 62, 118, GOLD_D, rot=-0.28)
    ellipse(392, 404, 38, 88, (176, 102, 34), rot=0.28)
    ellipse(632, 404, 38, 88, (176, 102, 34), rot=-0.28)
    ellipse_outline(386, 392, 62, 118, 7, (146, 84, 28), rot=0.28)
    ellipse_outline(638, 392, 62, 118, 7, (146, 84, 28), rot=-0.28)
    ellipse(512, 392, 148, 138, GOLD)                   # skull
    ellipse_outline(512, 392, 148, 138, 7, GOLD_D)
    ellipse(512, 330, 118, 82, GOLD_L)                  # forehead light
    ellipse(512, 470, 104, 76, CREAM)                   # muzzle
    ellipse(512, 440, 46, 34, INK)                      # nose
    ellipse(496, 428, 16, 10, (110, 96, 104))           # nose shine
    capsule(512, 472, 512, 496, 8, INK)
    # smug flat mouth, one corner lifted
    path(bez((448, 512), (492, 526), (540, 524), (582, 500)), 9, INK)
    capsule(582, 500, 594, 488, 9, INK)
    # eyes: huge, innocent, sliding sideways toward the cat
    for cx in (448, 576):
        ellipse(cx, 372, 40, 46, WHITE)
        circle(cx - 20, 360, 19, INK)                   # pupils averted up-left
        circle(cx - 27, 352, 7, WHITE)
    # raised brows: who, me?
    path(bez((406, 302), (442, 278), (482, 280), (500, 298)), 12, GOLD_D)
    path(bez((530, 298), (552, 278), (592, 280), (620, 302)), 12, GOLD_D)
    # cheek fluff + evidence worn as accessories
    blob(512, 252, 44, FLUFF, seed=13)                  # tuft on head
    blob(468, 282, 26, FLUFF, seed=14)
    blob(560, 448, 24, FLUFF, seed=15)                  # fluff on nose side
    blob(372, 486, 30, FLUFF, seed=16)                  # fluff on ear
    for cx, cy in ((430, 470), (596, 478), (512, 300)):
        circle(cx, cy, 6, GOLD_D)                       # freckle dots

    # ---- foreground evidence ----
    for cx, cy, r, sd in ((196, 812, 52, 21), (828, 810, 56, 22),
                           (330, 896, 46, 23), (700, 898, 48, 24),
                           (512, 912, 54, 25), (128, 906, 38, 26),
                           (902, 908, 40, 27)):
        ellipse(cx, cy + r * 0.4, r * 1.15, r * 0.3, RUG_D)
        blob(cx, cy, r, FLUFF, seed=sd)
    paw_print(238, 962, 20, (232, 214, 196), rot=0.4)   # guilty trail
    paw_print(420, 978, 21, (232, 214, 196), rot=0.2)
    paw_print(624, 976, 21, (232, 214, 196), rot=-0.2)
    paw_print(800, 958, 19, (232, 214, 196), rot=-0.4)
    # chewed slipper, abandoned at the scene
    ellipse(168, 952, 66, 28, TEAL_L, rot=-0.25)
    ellipse(196, 936, 44, 26, (34, 120, 120), rot=-0.25)
    blob(128, 940, 22, FLUFF, seed=31)
    # floating fluff in the air
    for cx, cy, r, sd in ((96, 318, 26, 41), (850, 420, 26, 42),
                           (286, 452, 22, 43), (760, 300, 20, 44),
                           (660, 238, 18, 45), (352, 222, 18, 46),
                           (918, 640, 30, 47), (104, 660, 26, 48)):
        blob(cx, cy, r, FLUFF, seed=sd)

    # ---- speech bubble: the denial, in writing ----
    poly([(438, 190), (500, 262), (556, 190)], WHITE)  # tail to dog
    path([(438, 190), (500, 262)], 9, INK)
    path([(556, 190), (500, 262)], 9, INK)
    rrect(118, 34, 906, 212, 52, WHITE)
    outline_rrect(118, 34, 906, 212, 52, 10, INK)
    text("IT WAS LIKE THAT", 512, 58, 62, INK)
    text("WHEN I GOT HERE.", 512, 132, 62, INK)


def write_png(path):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        for x in range(1024):
            r = g = b = 0
            for dy in range(S):
                i = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    j = i + dx * 3
                    r += px[j]; g += px[j + 1]; b += px[j + 2]
            n = S * S
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out, exist_ok=True)
    write_png(os.path.join(out, "entry.png"))


if __name__ == "__main__":
    main()
