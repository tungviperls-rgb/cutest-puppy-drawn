#!/usr/bin/env python3
"""Draw the Cutest Puppy — a cartoon puppy portrait, drawn entirely in code.

No image files, no network, no randomness: every pixel is produced here with
Pillow shapes (ellipses, polygons, arcs, rounded rectangles) on a 2048x2048
supersampled canvas, then downscaled to 1024x1024 for smooth edges.

Usage:
    python3 main.py
Writes entry.png to $MAKEFUN_OUTPUT_DIR (default /output in the grader,
otherwise ./output next to this script).
"""

import os

from PIL import Image, ImageDraw, ImageFilter

S = 2  # supersampling factor
W = 1024 * S
H = 1024 * S
CX = W // 2

# --- palette ---------------------------------------------------------------
CREAM = (255, 244, 230)
PEACH = (255, 214, 178)
PEACH_DARK = (247, 183, 140)
FUR = (232, 178, 110)        # warm golden tan
FUR_DARK = (196, 138, 76)    # ear / patch brown
FUR_LIGHT = (245, 205, 150)  # muzzle / forehead highlight
WHITE = (255, 253, 250)
OUTLINE = (96, 58, 32)       # soft dark-brown outline
EYE = (46, 28, 20)
NOSE = (58, 34, 28)
TONGUE = (244, 130, 150)
TONGUE_DARK = (228, 96, 120)
PINK = (255, 143, 171)
PINK_DARK = (233, 102, 138)
BLUSH = (255, 170, 165)


def ellipse(d, box, fill=None, outline=None, width=1):
    d.ellipse(box, fill=fill, outline=outline, width=width)


def draw_background(d):
    """Warm cream backdrop with a soft peach sun-glow and tiny paw prints."""
    d.rectangle([0, 0, W, H], fill=CREAM)
    # soft radial glow behind the puppy
    glow = Image.new("RGB", (W, H), PEACH)
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([CX - 620 * S, 300 * S, CX + 620 * S, 1560 * S], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(140 * S))
    base = Image.new("RGB", (W, H), CREAM)
    base.paste(glow, (0, 0), mask)
    return base


def paw(d, x, y, s, color):
    """One little paw print (one big pad + three toes)."""
    ellipse(d, [x - 26 * s, y - 18 * s, x + 26 * s, y + 22 * s], fill=color)
    for dx, dy in ((-34, -34), (0, -44), (34, -34)):
        ellipse(d, [x + dx * s - 13 * s, y + dy * s - 15 * s,
                    x + dx * s + 13 * s, y + dy * s + 15 * s], fill=color)


def heart(d, x, y, s, color):
    """Small heart from two circles + a triangle."""
    r = 14 * s
    ellipse(d, [x - 2 * r, y - r, x, y + r], fill=color)
    ellipse(d, [x, y - r, x + 2 * r, y + r], fill=color)
    d.polygon([(x - 2 * r, y), (x + 2 * r, y), (x, y + 2.6 * r)], fill=color)


def draw_ears(img):
    """Big floppy ears framing the head (rotated ellipses, smooth droop)."""
    for sx in (-1, 1):
        ear = Image.new("RGBA", (420 * S, 560 * S), (0, 0, 0, 0))
        ed = ImageDraw.Draw(ear)
        ellipse(ed, [30 * S, 30 * S, 390 * S, 530 * S],
                fill=FUR_DARK, outline=OUTLINE, width=6 * S)
        ellipse(ed, [105 * S, 130 * S, 315 * S, 470 * S], fill=(214, 158, 96))
        ear = ear.rotate(-sx * 28, resample=Image.BICUBIC, expand=True)
        ex = CX + sx * 330 * S - ear.width // 2
        ey = 300 * S - ear.height // 2 + 130 * S
        img.paste(ear, (ex, ey), ear)


def draw_head(d):
    """Round head + forehead tuft + cheek fur."""
    ellipse(d, [CX - 330 * S, 260 * S, CX + 330 * S, 920 * S],
            fill=FUR, outline=OUTLINE, width=6 * S)
    # forehead tuft (two little spikes, tips just inside the head outline)
    d.polygon([(CX - 70 * S, 300 * S), (CX - 30 * S, 248 * S),
               (CX + 5 * S, 295 * S)], fill=FUR, outline=OUTLINE, width=4 * S)
    d.polygon([(CX - 5 * S, 295 * S), (CX + 40 * S, 244 * S),
               (CX + 75 * S, 300 * S)], fill=FUR, outline=OUTLINE, width=4 * S)
    # lighter forehead patch
    ellipse(d, [CX - 150 * S, 300 * S, CX + 150 * S, 470 * S], fill=FUR_LIGHT)
    # cheek fluff
    ellipse(d, [CX - 335 * S, 640 * S, CX - 215 * S, 760 * S], fill=FUR_LIGHT)
    ellipse(d, [CX + 215 * S, 640 * S, CX + 335 * S, 760 * S], fill=FUR_LIGHT)


def draw_eye(d, ex, ey, flip=False):
    """One huge glossy eye with double highlight and lashes."""
    r = 78 * S
    ellipse(d, [ex - r, ey - r, ex + r, ey + r], fill=WHITE,
            outline=OUTLINE, width=5 * S)
    ir = 52 * S
    ellipse(d, [ex - ir, ey - ir + 6 * S, ex + ir, ey + ir + 6 * S], fill=EYE)
    # big main highlight
    hr = 20 * S
    ellipse(d, [ex - 30 * S, ey - 34 * S, ex - 30 * S + 2 * hr,
                ey - 34 * S + 2 * hr], fill=WHITE)
    # tiny second sparkle
    sr = 8 * S
    ellipse(d, [ex + 16 * S, ey + 18 * S, ex + 16 * S + 2 * sr,
                ey + 18 * S + 2 * sr], fill=WHITE)
    # lashes
    for ang, ln in ((-35, 26), (-8, 30), (20, 24)):
        import math
        a = math.radians(270 + ang)
        x0 = ex + int(math.cos(a) * (r - 4 * S))
        y0 = ey + int(math.sin(a) * (r - 4 * S))
        x1 = ex + int(math.cos(a) * (r + ln * S))
        y1 = ey + int(math.sin(a) * (r + ln * S))
        d.line([x0, y0, x1, y1], fill=OUTLINE, width=6 * S)


def draw_muzzle(d):
    """White muzzle, nose, mouth and tongue."""
    # muzzle
    ellipse(d, [CX - 195 * S, 640 * S, CX + 195 * S, 880 * S],
            fill=WHITE, outline=OUTLINE, width=5 * S)
    # nose
    d.polygon([(CX - 62 * S, 660 * S), (CX + 62 * S, 660 * S),
               (CX, 736 * S)], fill=NOSE)
    d.rounded_rectangle([CX - 62 * S, 648 * S, CX + 62 * S, 700 * S],
                        radius=26 * S, fill=NOSE)
    # nose shine
    ellipse(d, [CX - 38 * S, 656 * S, CX - 8 * S, 678 * S], fill=(255, 255, 255))
    # philtrum + mouth
    d.line([CX, 736 * S, CX, 776 * S], fill=OUTLINE, width=5 * S)
    d.arc([CX - 78 * S, 730 * S, CX, 830 * S], 0, 180, fill=OUTLINE, width=5 * S)
    d.arc([CX, 730 * S, CX + 78 * S, 830 * S], 0, 180, fill=OUTLINE, width=5 * S)
    # tongue sticking out, happy
    d.rounded_rectangle([CX - 46 * S, 800 * S, CX + 46 * S, 906 * S],
                        radius=40 * S, fill=TONGUE, outline=OUTLINE, width=5 * S)
    d.line([CX, 820 * S, CX, 884 * S], fill=TONGUE_DARK, width=4 * S)


def draw_bow(d):
    """Pink polka-dot bow on the right ear."""
    bx, by = CX + 300 * S, 330 * S
    d.polygon([(bx - 110 * S, by - 62 * S), (bx - 16 * S, by - 8 * S),
               (bx - 16 * S, by + 8 * S), (bx - 110 * S, by + 62 * S)],
              fill=PINK, outline=OUTLINE, width=5 * S)
    d.polygon([(bx + 110 * S, by - 62 * S), (bx + 16 * S, by - 8 * S),
               (bx + 16 * S, by + 8 * S), (bx + 110 * S, by + 62 * S)],
              fill=PINK, outline=OUTLINE, width=5 * S)
    ellipse(d, [bx - 30 * S, by - 30 * S, bx + 30 * S, by + 30 * S],
            fill=PINK_DARK, outline=OUTLINE, width=5 * S)
    for px, py in ((-78, -30), (-78, 30), (78, -30), (78, 30), (-40, 0), (40, 0)):
        ellipse(d, [bx + px * S - 8 * S, by + py * S - 8 * S,
                    bx + px * S + 8 * S, by + py * S + 8 * S], fill=WHITE)


def draw_paws(d):
    """Two tiny front paws tucked under the chin, overlapping the head."""
    for sx in (-1, 1):
        px = CX + sx * 190 * S
        ellipse(d, [px - 95 * S, 852 * S, px + 95 * S, 990 * S],
                fill=WHITE, outline=OUTLINE, width=5 * S)
        for i, dx in enumerate((-42, 0, 42)):
            d.line([px + dx * S, 890 * S, px + dx * S, 924 * S],
                   fill=(214, 178, 150), width=4 * S)


def main():
    img = draw_background(ImageDraw.Draw(Image.new("RGB", (W, H), CREAM)))
    d = ImageDraw.Draw(img, "RGBA")

    # background confetti: soft paws + hearts
    paw(d, 130, 180, 0.55, (255, 205, 190))
    paw(d, 900, 130, 0.45, (255, 205, 190))
    paw(d, 950, 880, 0.5, (255, 205, 190))
    paw(d, 90, 830, 0.5, (255, 205, 190))
    heart(d, 130, 480, 0.8, (255, 178, 190))
    heart(d, 905, 520, 0.7, (255, 178, 190))
    heart(d, 480, 90, 0.6, (255, 190, 200))

    draw_ears(img)
    d = ImageDraw.Draw(img, "RGBA")
    draw_head(d)
    draw_eye(d, CX - 150 * S, 540 * S)
    draw_eye(d, CX + 150 * S, 540 * S)
    # blush cheeks
    ellipse(d, [CX - 268 * S, 640 * S, CX - 188 * S, 684 * S], fill=BLUSH)
    ellipse(d, [CX + 188 * S, 640 * S, CX + 268 * S, 684 * S], fill=BLUSH)
    draw_muzzle(d)
    draw_bow(d)
    draw_paws(d)

    img = img.resize((1024, 1024), Image.LANCZOS)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if not out_dir:
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    img.save(path, "PNG", optimize=True)
    print(f"Wrote {path} ({img.size[0]}x{img.size[1]})")


if __name__ == "__main__":
    main()
