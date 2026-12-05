#!/usr/bin/env python3
"""Draw the Cutest Puppy — a cartoon puppy portrait, drawn entirely in code.

Pure Python standard library only: no Pillow, no third-party packages, no
network, no image files, no randomness. A small scanline rasterizer draws
shapes (ellipses, rotated ellipses, polygons, arcs, rounded rectangles, thick
lines) on a 2048x2048 canvas, which is box-downsampled to 1024x1024 and
written as a PNG with a hand-rolled encoder (zlib + struct).

Why no Pillow: the grader runs `python3 -P -s /bot/main.py` in the pinned
official python image, which ships no Pillow and no other packages, and the
rules say everything the entry runs must be in its repository. The first
version imported PIL and was refused with "Run did not complete" (exit 1) —
local runs only passed because Pillow happens to be installed here.

Usage:
    python3 main.py
Writes entry.png to $MAKEFUN_OUTPUT_DIR (default /output in the grader,
otherwise ./output next to this script).
"""

import math
import os
import struct
import zlib

W = 2048
H = 2048
CX = W // 2
OUT_W = 1024
OUT_H = 1024

# --- palette ---------------------------------------------------------------
CREAM = (255, 244, 230)
PEACH = (255, 214, 178)
PEACH_DARK = (247, 183, 140)
FUR = (232, 178, 110)        # warm golden tan
FUR_DARK = (196, 138, 76)    # ear / patch brown
FUR_LIGHT = (245, 205, 150)  # muzzle / forehead highlight
WHITE = (255, 253, 250)
PURE_WHITE = (255, 255, 255)
OUTLINE = (96, 58, 32)       # soft dark-brown outline
EYE = (46, 28, 20)
NOSE = (58, 34, 28)
TONGUE = (244, 130, 150)
TONGUE_DARK = (228, 96, 120)
PINK = (255, 143, 171)
PINK_DARK = (233, 102, 138)
BLUSH = (255, 170, 165)
INNER_EAR = (214, 158, 96)
TOE = (214, 178, 150)
CONFETTI_PAW = (255, 205, 190)
CONFETTI_HEART = (255, 178, 190)
CONFETTI_HEART2 = (255, 190, 200)


# --- canvas ----------------------------------------------------------------
_PATTERNS = {}


def _pattern(color):
    p = _PATTERNS.get(color)
    if p is None:
        p = bytes(color) * W
        _PATTERNS[color] = p
    return p


class Canvas:
    """RGB canvas as a list of bytearray rows (3 bytes per pixel)."""

    def __init__(self, w, h, color):
        self.w = w
        self.h = h
        self.rows = [bytearray(bytes(color) * w) for _ in range(h)]

    def span(self, y, x0, x1, color):
        """Fill row y from x0 (inclusive) to x1 (exclusive) with color."""
        if y < 0 or y >= self.h or x1 <= 0 or x0 >= self.w:
            return
        if x0 < 0:
            x0 = 0
        if x1 > self.w:
            x1 = self.w
        if x1 <= x0:
            return
        row = self.rows[y]
        a, b = x0 * 3, x1 * 3
        row[a:b] = _pattern(color)[:b - a]

    def rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            self.span(y, x0, x1 + 1, color)

    def _ellipse(self, cx, cy, rx, ry, color):
        if rx <= 0 or ry <= 0:
            return
        for y in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (y - cy) / ry
            dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
            self.span(y, int(cx - dx), int(cx + dx) + 1, color)

    def ellipse(self, cx, cy, rx, ry, color, outline=None, ow=0):
        if outline is not None and ow > 0:
            self._ellipse(cx, cy, rx + ow, ry + ow, outline)
        self._ellipse(cx, cy, rx, ry, color)

    def _rot_ellipse(self, cx, cy, rx, ry, angle_deg, color):
        if rx <= 0 or ry <= 0:
            return
        th = math.radians(angle_deg)
        u, v = math.cos(th), math.sin(th)
        a2, b2 = float(rx * rx), float(ry * ry)
        A = u * u / a2 + v * v / b2
        R = int(math.sqrt(a2 * v * v + b2 * u * u)) + 1
        for y in range(max(0, cy - R), min(self.h, cy + R + 1)):
            dy = y - cy
            B = 2.0 * dy * u * v * (1.0 / a2 - 1.0 / b2)
            C = dy * dy * (v * v / a2 + u * u / b2) - 1.0
            disc = B * B - 4.0 * A * C
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            x0 = cx + (-B - sq) / (2.0 * A)
            x1 = cx + (-B + sq) / (2.0 * A)
            self.span(y, int(x0), int(x1) + 1, color)

    def rotated_ellipse(self, cx, cy, rx, ry, angle_deg, color,
                        outline=None, ow=0):
        if outline is not None and ow > 0:
            self._rot_ellipse(cx, cy, rx + ow, ry + ow, angle_deg, outline)
        self._rot_ellipse(cx, cy, rx, ry, angle_deg, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        ymin = max(0, int(math.floor(min(ys))))
        ymax = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, int(xs[i]), int(xs[i + 1]) + 1, color)

    def thick_line(self, x0, y0, x1, y1, color, width):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        r = width / 2.0
        if L == 0:
            self._ellipse(int(x0), int(y0), int(r), int(r), color)
            return
        nx, ny = -dy / L * r, dx / L * r
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)
        self._ellipse(int(x0), int(y0), int(r), int(r), color)
        self._ellipse(int(x1), int(y1), int(r), int(r), color)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, color, width):
        steps = max(8, int((end_deg - start_deg) / 3))
        prev = None
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            x = cx + rx * math.cos(a)
            y = cy + ry * math.sin(a)
            if prev is not None:
                self.thick_line(prev[0], prev[1], x, y, color, width)
            prev = (x, y)

    def _rrect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for ccx, ccy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                         (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self._ellipse(ccx, ccy, r, r, color)

    def rounded_rect(self, x0, y0, x1, y1, r, color, outline=None, ow=0):
        if outline is not None and ow > 0:
            self._rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, outline)
        self._rrect(x0, y0, x1, y1, r, color)


def _mix(c1, c2, f):
    """Blend c1 towards c2 by f (0 -> c1, 1 -> c2)."""
    return (int(c1[0] + (c2[0] - c1[0]) * f + 0.5),
            int(c1[1] + (c2[1] - c1[1]) * f + 0.5),
            int(c1[2] + (c2[2] - c1[2]) * f + 0.5))


def draw_glow(cv):
    """Soft peach sun-glow behind the puppy: a big ellipse fading to cream.

    Approximates a blurred mask with a smoothstep falloff centred on the
    ellipse edge (full peach inside, cream outside), drawn as short spans
    with per-segment blend factors.
    """
    gcx, gcy, grx, gry = CX, 1860, 1240, 1260
    K = 48
    for y in range(600, H):
        dy = (y - gcy) / gry
        if abs(dy) >= 1.0:
            continue
        hw = grx * math.sqrt(1.0 - dy * dy)
        x0, x1 = gcx - hw, gcx + hw
        step = (x1 - x0) / K
        for k in range(K):
            xa = x0 + step * k
            xb = x0 + step * (k + 1)
            xm = (xa + xb) / 2.0
            d = math.sqrt(((xm - gcx) / grx) ** 2 + dy * dy)
            # softer falloff than the blurred mask's edge: full peach
            # below 0.72, cream above 1.28
            t = (d - 0.72) / 0.56
            if t <= 0.0:
                f = 1.0
            elif t >= 1.0:
                f = 0.0
            else:
                f = 1.0 - (t * t * (3.0 - 2.0 * t))
            if f <= 0.0:
                continue
            if f >= 1.0:
                cv.span(y, int(xa), int(xb) + 1, PEACH)
            else:
                cv.span(y, int(xa), int(xb) + 1, _mix(PEACH, CREAM, 1.0 - f))


def paw(cv, x, y, s, color):
    """One little paw print (one big pad + three toes)."""
    cv.ellipse(x, y, int(26 * s), int(22 * s), color)
    for dx, dy in ((-34, -34), (0, -44), (34, -34)):
        cv.ellipse(int(x + dx * s), int(y + dy * s),
                   int(13 * s), int(15 * s), color)


def heart(cv, x, y, s, color):
    """Small heart from two circles + a triangle."""
    r = int(14 * s)
    cv.ellipse(x - r, y, r, r, color)
    cv.ellipse(x + r, y, r, r, color)
    cv.polygon([(x - 2 * r, y), (x + 2 * r, y), (x, int(y + 2.6 * r))],
               color)


def draw_ears(cv):
    """Big floppy ears framing the head (rotated ellipses, smooth droop).

    Ear centres sit at (CX +/- 660, 860); the tops tilt outward (left ear
    -28 degrees, right ear +28 degrees).
    """
    for sx, ang in ((-1, -28), (1, 28)):
        ecx, ecy = CX + sx * 660, 860
        # inner-ear patch centre, offset from the ear centre by the same
        # rotation applied to the original (0, +40) layer offset
        off = (-40 * math.sin(math.radians(ang)),
               40 * math.cos(math.radians(ang)))
        cv.rotated_ellipse(ecx, ecy, 360, 500, ang, FUR_DARK,
                           outline=OUTLINE, ow=12)
        cv.rotated_ellipse(int(ecx + off[0]), int(ecy + off[1]),
                           210, 340, ang, INNER_EAR)


def draw_head(cv):
    """Round head + forehead tuft + cheek fur."""
    cv.ellipse(CX, 1180, 660, 660, FUR, outline=OUTLINE, ow=12)
    # forehead tuft (two little spikes, tips just inside the head outline)
    for tri in ([(CX - 140, 600), (CX - 60, 496), (CX + 10, 590)],
                [(CX - 10, 590), (CX + 80, 488), (CX + 150, 600)]):
        cv.polygon(tri, FUR)
        for i in range(3):
            x0, y0 = tri[i]
            x1, y1 = tri[(i + 1) % 3]
            cv.thick_line(x0, y0, x1, y1, OUTLINE, 8)
    # lighter forehead patch
    cv.ellipse(CX, 770, 300, 170, FUR_LIGHT)
    # cheek fluff
    cv.ellipse(CX - 550, 1400, 120, 120, FUR_LIGHT)
    cv.ellipse(CX + 550, 1400, 120, 120, FUR_LIGHT)


def draw_eye(cv, ex, ey):
    """One huge glossy eye with double highlight and lashes."""
    cv.ellipse(ex, ey, 156, 156, WHITE, outline=OUTLINE, ow=10)
    cv.ellipse(ex, ey + 12, 104, 104, EYE)
    # big main highlight
    cv.ellipse(ex - 20, ey - 28, 40, 40, PURE_WHITE)
    # tiny second sparkle
    cv.ellipse(ex + 48, ey + 52, 16, 16, PURE_WHITE)
    # lashes fanning up from the top of the eye
    for ang, ln in ((-35, 26), (-8, 30), (20, 24)):
        a = math.radians(270 + ang)
        r0 = 156 - 8
        r1 = 156 + ln * 2
        x0 = ex + int(math.cos(a) * r0)
        y0 = ey + int(math.sin(a) * r0)
        x1 = ex + int(math.cos(a) * r1)
        y1 = ey + int(math.sin(a) * r1)
        cv.thick_line(x0, y0, x1, y1, OUTLINE, 12)


def draw_muzzle(cv):
    """White muzzle, nose, mouth and tongue."""
    cv.ellipse(CX, 1520, 390, 240, WHITE, outline=OUTLINE, ow=10)
    # nose
    cv.polygon([(CX - 124, 1320), (CX + 124, 1320), (CX, 1472)], NOSE)
    cv.rounded_rect(CX - 124, 1296, CX + 124, 1400, 52, NOSE)
    # nose shine (centred on the nose top: nose spans CX-124..CX+124 at
    # y 1296..1400, shine sits just left of the nose centre line)
    cv.ellipse(CX - 46, 1334, 30, 22, PURE_WHITE)
    # philtrum + mouth (two U-shaped smile arcs)
    cv.thick_line(CX, 1472, CX, 1552, OUTLINE, 10)
    cv.arc(CX - 78, 1560, 78, 100, 0, 180, OUTLINE, 10)
    cv.arc(CX + 78, 1560, 78, 100, 0, 180, OUTLINE, 10)
    # tongue sticking out, happy
    cv.rounded_rect(CX - 92, 1600, CX + 92, 1812, 80, TONGUE,
                    outline=OUTLINE, ow=10)
    cv.thick_line(CX, 1640, CX, 1768, TONGUE_DARK, 8)


def draw_bow(cv):
    """Pink polka-dot bow on the right ear."""
    bx, by = CX + 600, 660
    for quad in ([(bx - 220, by - 124), (bx - 32, by - 16),
                  (bx - 32, by + 16), (bx - 220, by + 124)],
                 [(bx + 220, by - 124), (bx + 32, by - 16),
                  (bx + 32, by + 16), (bx + 220, by + 124)]):
        cv.polygon(quad, PINK)
        for i in range(4):
            x0, y0 = quad[i]
            x1, y1 = quad[(i + 1) % 4]
            cv.thick_line(x0, y0, x1, y1, OUTLINE, 10)
    cv.ellipse(bx, by, 60, 60, PINK_DARK, outline=OUTLINE, ow=10)
    for px, py in ((-156, -60), (-156, 60), (156, -60), (156, 60),
                   (-80, 0), (80, 0)):
        cv.ellipse(bx + px, by + py, 16, 16, PURE_WHITE)


def draw_paws(cv):
    """Two tiny front paws tucked under the chin, overlapping the head."""
    for sx in (-1, 1):
        px = CX + sx * 380
        cv.ellipse(px, 1842, 190, 138, WHITE, outline=OUTLINE, ow=10)
        for dx in (-84, 0, 84):
            cv.thick_line(px + dx, 1780, px + dx, 1848, TOE, 8)


def downsample(rows):
    """Box-average the 2048x2048 canvas down to 1024x1024."""
    out = []
    for oy in range(OUT_H):
        r0 = rows[2 * oy]
        r1 = rows[2 * oy + 1]
        orow = bytearray(OUT_W * 3)
        for ox in range(OUT_W):
            i = ox * 6
            orow[ox * 3] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3] + 2) >> 2
            orow[ox * 3 + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1]
                                + r1[i + 4] + 2) >> 2
            orow[ox * 3 + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2]
                                + r1[i + 5] + 2) >> 2
        out.append(orow)
    return out


def _chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return c


def write_png(path, rows, w, h):
    """Write RGB rows as a PNG (color type 2, 8-bit, filter 0 per row)."""
    raw = bytearray()
    for row in rows:
        raw.append(0)
        raw += row
    data = zlib.compress(bytes(raw), 6)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", data)
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    cv = Canvas(W, H, CREAM)
    draw_glow(cv)

    # background confetti: soft paws + hearts
    paw(cv, 130, 180, 0.55, CONFETTI_PAW)
    paw(cv, 900, 130, 0.45, CONFETTI_PAW)
    paw(cv, 950, 880, 0.5, CONFETTI_PAW)
    paw(cv, 90, 830, 0.5, CONFETTI_PAW)
    heart(cv, 130, 480, 0.8, CONFETTI_HEART)
    heart(cv, 905, 520, 0.7, CONFETTI_HEART)
    heart(cv, 480, 90, 0.6, CONFETTI_HEART2)

    draw_ears(cv)
    draw_head(cv)
    draw_eye(cv, CX - 300, 1080)
    draw_eye(cv, CX + 300, 1080)
    # blush cheeks
    cv.ellipse(CX - 456, 1324, 80, 44, BLUSH)
    cv.ellipse(CX + 456, 1324, 80, 44, BLUSH)
    draw_muzzle(cv)
    draw_bow(cv)
    draw_paws(cv)

    rows = downsample(cv.rows)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not out_dir:
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    write_png(path, rows, OUT_W, OUT_H)
    # The grader reads /output as a different user, so the file must be
    # world-readable regardless of the process umask (mode 0644).
    os.chmod(path, 0o644)
    print(f"Wrote {path} ({OUT_W}x{OUT_H})")


if __name__ == "__main__":
    main()
