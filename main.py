#!/usr/bin/env python3
"""Shiba Barista Latte Art Sprint

A single square illustration, rasterized from scratch with the Python
standard library only (no PIL, no dependencies). Shapes are painted as
scanline spans on a 2x supersampled canvas, box-downsampled to
1024x1024, and encoded as PNG with zlib. Fully deterministic:
byte-identical output on every run.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersampling factor
SIZE = 1024
W = SIZE * SS
INK = (74, 47, 36)          # warm brown used for outlines
px = bytearray(W * W * 3)


def _span(y, x0, x1, c):
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    for y in range(max(0, y0), min(W, y1 + 1)):
        _span(y, x0, x1, c)


def vgrad(x0, y0, x1, y1, top, bottom):
    """Vertical gradient rectangle."""
    steps = max(1, int(y1 - y0))
    for i in range(steps + 1):
        t = i / steps
        c = tuple(round(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        rect(x0, y0 + i, x1, y0 + i + 1, c)


def ell(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * SS, cy * SS, max(1.0, rx * SS), max(1.0, ry * SS)
    for dy in range(-int(ry), int(ry) + 1):
        t = 1.0 - (dy / ry) ** 2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        _span(int(cy) + dy, int(cx - dx), int(cx + dx), c)


def oell(cx, cy, rx, ry, c, w=5, ink=INK):
    """Ellipse with an ink outline."""
    ell(cx, cy, rx + w, ry + w, ink)
    ell(cx, cy, rx, ry, c)


def ring(cx, cy, rx, ry, w, c):
    cx, cy, rx, ry, w = cx * SS, cy * SS, rx * SS, ry * SS, w * SS
    irx, iry = max(1.0, rx - w), max(1.0, ry - w)
    for dy in range(-int(ry), int(ry) + 1):
        t = 1.0 - (dy / ry) ** 2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        y = int(cy) + dy
        ti = 1.0 - (dy / iry) ** 2
        if ti <= 0:
            _span(y, int(cx - dx), int(cx + dx), c)
        else:
            idx = irx * math.sqrt(ti)
            _span(y, int(cx - dx), int(cx - idx), c)
            _span(y, int(cx + idx), int(cx + dx), c)


def poly(pts, c):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(W, int(max(ys)) + 1)):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(xs[i]), int(xs[i + 1]), c)


def disc(cx, cy, r, c):
    ell(cx, cy, r, r, c)


def line(p0, p1, w, c):
    """Thick round-capped segment."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d * w / 2, dx / d * w / 2
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
          (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)
    disc(x0, y0, w / 2, c)
    disc(x1, y1, w / 2, c)


def stroke(pts, w, c):
    """Thick polyline through sampled points."""
    for a, b in zip(pts, pts[1:]):
        line(a, b, w, c)


def curve(pts, w, c):
    """Smooth thick stroke: Catmull-Rom spline through pts."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(len(p) - 3):
        p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
        steps = max(4, int(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 6))
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in (0, 1)))
    out.append(pts[-1])
    stroke(out, w, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    """Elliptical arc stroke, angles in degrees (0 = right, CCW positive
    in math convention but y grows downward, so positive sweeps clockwise
    on screen)."""
    steps = max(8, int(abs(a1 - a0) / 3))
    pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
            cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
           for i in range(steps + 1)]
    stroke(pts, w, c)


def blend_ell(cx, cy, rx, ry, c, alpha):
    """Translucent ellipse (soft shadows, glosses, light patches)."""
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for dy in range(-int(ry), int(ry) + 1):
        t = 1.0 - (dy / ry) ** 2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        y = int(cy) + dy
        if y < 0 or y >= W:
            continue
        for x in range(max(0, int(cx - dx)), min(W, int(cx + dx) + 1)):
            i = (y * W + x) * 3
            for k in range(3):
                px[i + k] = int(px[i + k] * (1 - alpha) + c[k] * alpha)


def heart(cx, cy, s, c):
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 16, cy - y * s / 16))
    poly(pts, c)


def sparkle(cx, cy, s, c):
    poly([(cx, cy - s), (cx + s * 0.22, cy - s * 0.22), (cx + s, cy),
          (cx + s * 0.22, cy + s * 0.22), (cx, cy + s),
          (cx - s * 0.22, cy + s * 0.22), (cx - s, cy),
          (cx - s * 0.22, cy - s * 0.22)], c)


def leaf(cx, cy, length, angle, c, width=0.34):
    """Pointed leaf shape rotated by angle degrees."""
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for side in (1, -1):
        rng = range(13) if side == 1 else range(12, -1, -1)
        for i in rng:
            t = i / 12
            lx = (t - 0.5) * length
            ly = side * math.sin(math.pi * t) * length * width / 2
            pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    poly(pts, c)


def bean(cx, cy, angle, c=(110, 66, 38)):
    """A coffee bean: rotated ellipse with a centre crease."""
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(28):
        t = 2 * math.pi * i / 28
        lx, ly = 17 * math.cos(t), 11 * math.sin(t)
        pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    poly(pts, c)
    crease = []
    for i in range(9):
        t = i / 8
        lx = (t - 0.5) * 30
        ly = math.sin(t * math.pi * 2) * 3.5
        crease.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    stroke(crease, 3.5, (74, 42, 24))


def paw_print(cx, cy, s, c, angle=0):
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)

    def rot(dx, dy):
        return cx + dx * ca - dy * sa, cy + dx * sa + dy * ca

    ex, ey = rot(0, s * 0.25)
    ell(ex, ey, s * 0.52, s * 0.42, c)
    for dx, dy in ((-0.62, -0.28), (-0.22, -0.52), (0.22, -0.52), (0.62, -0.28)):
        tx, ty = rot(dx * s, dy * s)
        ell(tx, ty, s * 0.2, s * 0.26, c)


# ---------------------------------------------------------------- scene
def draw():
    # ---- cafe wall and floor of the counter area
    vgrad(0, 0, 1024, 760, (252, 236, 210), (240, 210, 170))
    rect(0, 760, 1024, 1024, (138, 88, 54))            # counter front
    for x in range(40, 1024, 118):                     # counter planks
        line((x, 782), (x, 1010), 5, (116, 72, 42))
    rect(0, 724, 1024, 766, (198, 140, 88))            # counter top
    rect(0, 724, 1024, 736, (222, 166, 110))
    line((0, 766), (1024, 766), 6, INK)

    # ---- arched window, left
    poly([(86, 560), (86, 300), (120, 190), (200, 128), (282, 190),
          (316, 300), (316, 560)], (122, 78, 50))
    poly([(104, 544), (104, 306), (134, 206), (200, 150), (268, 206),
          (298, 306), (298, 544)], (172, 218, 234))
    disc(248, 238, 34, (255, 214, 92))                 # sun
    for cx, cy, s in ((150, 300, 30), (186, 288, 38), (222, 302, 28),
                      (160, 430, 24), (196, 420, 30)):
        ell(cx, cy, s, s * 0.55, (255, 252, 246))      # clouds
    line((201, 152), (201, 544), 10, (122, 78, 50))    # mullions
    line((104, 392), (298, 392), 10, (122, 78, 50))
    rect(72, 544, 330, 572, (150, 98, 60))             # sill
    line((72, 572), (330, 572), 6, INK)
    # plant on the sill
    poly([(146, 544), (158, 496), (210, 496), (222, 544)], (196, 102, 66))
    line((146, 544), (222, 544), 6, INK)
    for ang, ln in ((-115, 92), (-80, 108), (-45, 92), (-140, 70), (-20, 70)):
        leaf(184 + 34 * math.cos(math.radians(ang)),
             492 + 34 * math.sin(math.radians(ang)), ln, ang, (84, 158, 92))

    # ---- menu board with a chalk cup (no lettering), right
    rect(712, 118, 966, 356, (96, 62, 40))
    rect(728, 134, 950, 340, (52, 84, 82))
    arc(822, 216, 52, 40, 0, 180, 7, (245, 240, 222))  # chalk cup bowl
    line((770, 216), (874, 216), 7, (245, 240, 222))
    arc(886, 222, 20, 24, -80, 80, 7, (245, 240, 222))  # handle
    heart(822, 196, 26, (245, 240, 222))
    line((762, 292), (882, 292), 6, (245, 240, 222))   # saucer line
    for i, wd in enumerate((120, 84, 104)):            # chalk squiggles
        curve([(764, 312 + i * 0), (764 + wd * 0.3, 306),
               (764 + wd * 0.6, 318), (764 + wd, 312)], 5, (214, 226, 214)) \
            if i == 0 else None

    # ---- shelf with cups under the board
    rect(700, 470, 972, 490, (150, 98, 60))
    line((700, 490), (972, 490), 6, INK)
    for i, c in enumerate(((214, 96, 84), (240, 178, 84), (96, 160, 168))):
        x = 742 + i * 82
        poly([(x, 424), (x + 54, 424), (x + 48, 470), (x + 6, 470)], c)
        arc(x + 62, 446, 13, 15, -80, 80, 6, c)
    poly([(918, 470), (926, 430), (958, 430), (966, 470)], (196, 102, 66))
    for ang in (-120, -85, -50):
        leaf(942 + 20 * math.cos(math.radians(ang)),
             428 + 20 * math.sin(math.radians(ang)), 58, ang, (84, 158, 92))

    # ---- hanging lamps
    for lx in (408, 648):
        line((lx, 0), (lx, 118), 6, INK)
        poly([(lx - 58, 176), (lx - 26, 112), (lx + 26, 112), (lx + 58, 176)],
             (232, 164, 62))
        stroke([(lx - 58, 176), (lx - 26, 112), (lx + 26, 112), (lx + 58, 176)],
               6, INK)
        disc(lx, 182, 17, (255, 226, 140))
        blend_ell(lx, 216, 86, 52, (255, 224, 150), 0.35)

    # ---- shiba body behind the counter
    ell(512, 742, 216, 196, INK)
    ell(512, 736, 208, 190, (250, 244, 230))           # shirt
    # apron
    poly([(428, 592), (596, 592), (640, 762), (384, 762)], (46, 128, 134))
    stroke([(428, 592), (384, 762)], 7, INK)
    stroke([(596, 592), (640, 762)], 7, INK)
    line((428, 592), (596, 592), 7, INK)
    curve([(452, 596), (470, 540), (512, 526), (554, 540), (572, 596)],
          13, (46, 128, 134))                          # neck strap
    rect(468, 676, 556, 744, (38, 110, 116))           # pocket
    stroke([(468, 676), (556, 676), (556, 744), (468, 744), (468, 676)], 6, INK)
    heart(512, 640, 30, (250, 244, 230))               # apron logo
    rect(0, 760, 1024, 1024, (138, 88, 54))            # counter front over body
    for x in range(40, 1024, 118):
        line((x, 782), (x, 1010), 5, (116, 72, 42))
    rect(0, 724, 1024, 766, (198, 140, 88))
    rect(0, 724, 1024, 736, (222, 166, 110))
    line((0, 766), (1024, 766), 6, INK)

    # ---- ears (behind head)
    for pts, inner in (
            ([(392, 372), (404, 178), (510, 288)], [(424, 330), (432, 228), (486, 292)]),
            ([(632, 372), (620, 178), (514, 288)], [(600, 330), (592, 228), (538, 292)])):
        poly(pts, (224, 132, 62))
        stroke(pts + [pts[0]], 8, INK)
        poly(inner, (246, 178, 158))

    # ---- head
    oell(512, 428, 188, 168, (234, 148, 74), 6)
    ell(408, 500, 74, 62, (255, 240, 216))             # cream cheeks
    ell(616, 500, 74, 62, (255, 240, 216))
    ell(512, 522, 98, 72, (255, 244, 224))             # muzzle
    ell(512, 486, 30, 21, (58, 40, 34))                # nose
    ell(502, 479, 10, 6, (140, 110, 100))
    curve([(512, 506), (512, 524), (494, 536), (478, 528)], 6, INK)
    curve([(512, 524), (530, 536), (546, 528)], 6, INK)
    # focused eyes, pupils dropped toward the cup (down-right)
    for ex in (436, 588):
        ell(ex, 428, 27, 31, (255, 252, 246))
        ell(ex + 7, 440, 15, 18, (48, 34, 28))
        disc(ex + 12, 433, 5, (255, 255, 255))
    line((404, 390), (460, 400), 10, (150, 88, 44))    # concentrating brows
    line((620, 390), (564, 400), 10, (150, 88, 44))
    ell(392, 478, 30, 16, (248, 168, 140))             # blush
    ell(632, 478, 30, 16, (248, 168, 140))
    arc(512, 330, 120, 66, 205, 335, 7, (196, 108, 48))  # forehead tuft line

    # ---- left arm resting on the counter, paw steadying the saucer
    curve([(396, 650), (470, 716), (586, 730)], 56, (234, 148, 74))
    curve([(396, 650), (470, 716), (586, 730)], 56, (234, 148, 74))
    oell(606, 728, 40, 26, (255, 240, 216), 5)
    for dx in (-18, 0, 18):
        line((606 + dx, 716), (606 + dx, 734), 5, (196, 150, 110))

    # ---- right arm reaching to the pitcher
    curve([(636, 640), (742, 652), (838, 588)], 54, (234, 148, 74))

    # ---- cup and saucer on the counter (right)
    blend_ell(762, 748, 118, 18, (90, 56, 34), 0.35)
    oell(762, 738, 104, 22, (240, 234, 224), 5)        # saucer
    arc(848, 700, 30, 34, -75, 75, 13, INK)            # handle outline
    arc(848, 700, 30, 34, -75, 75, 7, (252, 250, 246))
    poly([(684, 664), (840, 664), (824, 736), (700, 736)], (252, 250, 246))
    stroke([(684, 664), (700, 736), (824, 736), (840, 664)], 7, INK)
    ell(762, 664, 78, 20, (122, 72, 40))               # coffee surface
    ring(762, 664, 84, 24, 7, INK)
    heart(762, 668, 34, (250, 238, 214))               # latte-art heart
    sparkle(664, 618, 20, (240, 178, 84))
    sparkle(884, 640, 15, (240, 178, 84))

    # ---- steel milk pitcher, tilted, spout over the cup
    poly([(726, 570), (762, 502), (862, 514), (852, 620), (764, 626)],
         (186, 196, 206))
    stroke([(726, 570), (762, 502), (862, 514), (852, 620), (764, 626),
            (726, 570)], 7, INK)
    ell(812, 508, 52, 15, (252, 248, 238))             # milk surface
    ring(812, 508, 56, 18, 6, INK)
    poly([(752, 534), (786, 530), (780, 614), (758, 616)], (214, 222, 230))
    arc(884, 566, 30, 40, -80, 80, 12, INK)            # pitcher handle
    arc(884, 566, 30, 40, -80, 80, 6, (160, 170, 182))
    oell(884, 566, 34, 30, (255, 240, 216), 5)         # gripping paw
    for dy in (-14, 0, 14):
        line((866, 566 + dy), (884, 566 + dy), 5, (196, 150, 110))

    # ---- the pour: a thin milk stream from spout to latte heart
    curve([(730, 574), (738, 614), (750, 652)], 8, (252, 248, 238))
    curve([(730, 574), (738, 614), (750, 652)], 3, (232, 222, 204))
    disc(756, 660, 7, (252, 248, 238))

    # ---- steam curls either side of the stream
    for sx in (692,):
        curve([(sx, 636), (sx - 14, 604), (sx + 12, 574), (sx - 6, 544)],
              8, (255, 252, 244))

    # ---- croissant plate, left of the counter
    blend_ell(268, 748, 116, 16, (90, 56, 34), 0.35)
    oell(268, 738, 104, 22, (240, 234, 224), 5)
    for i, (cx, r) in enumerate(((206, 30), (244, 40), (284, 44), (324, 34))):
        oell(cx, 716 - (12 if i in (1, 2) else 0), r, r * 0.72,
             (226, 162, 84), 5)
    for cx in (244, 284):
        arc(cx, 700, 22, 26, 200, 340, 5, (188, 120, 56))

    # ---- scattered coffee beans on the counter
    for cx, cy, a in ((452, 742, 24), (492, 752, -30), (908, 744, 40),
                      (946, 756, -18), (120, 748, 12)):
        bean(cx, cy, a)



def render():
    draw()
    # box-downsample SS x SS -> SIZE x SIZE
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        for x in range(SIZE):
            o = (y * SIZE + x) * 3
            for k in range(3):
                total = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * W + x * SS) * 3 + k
                    for dx in range(SS):
                        total += px[base + dx * 3]
                out[o + k] = total // (SS * SS)
    raw = b"".join(b"\x00" + bytes(out[y * SIZE * 3:(y + 1) * SIZE * 3])
                   for y in range(SIZE))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    data = render()
    written = []
    # Primary contract location for the judge.
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as f:
            f.write(data)
        written.append("/output/entry.png")
    except OSError:
        pass
    # Best-effort copy beside this script (the repo dir may be read-only
    # in the judging environment, hence the guard).
    try:
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "entry.png")
        with open(here, "wb") as f:
            f.write(data)
        written.append(here)
    except OSError:
        pass
    print("wrote %d bytes to %s" % (len(data), ", ".join(written) or "nowhere"))


if __name__ == "__main__":
    main()
