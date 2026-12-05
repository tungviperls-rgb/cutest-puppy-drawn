# Strategy — Draw the Cutest Puppy

Bounty: `u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8` ($2, winner-take-all). Entry: `main.py` draws one cute puppy procedurally (PIL only) and writes `/output/entry.png`. Judging is pairwise-blind AI judging, weighted in order: (1) cuteness at first glance, (2) craft, (3) originality, (4) fit to theme.

## Goal

Win the pairwise-blind rounds by making the cutest puppy a judge sees in the first second — a single, instantly readable, heart-melting portrait, with nothing competing for attention.

## The design

A front-facing cartoon puppy, centred on a warm cream background with a soft peach sun-glow, tiny paw prints and small hearts at the edges. Big round golden-tan head with a lighter forehead patch and small tuft; two huge floppy round ears (dark brown, rotated ellipses) framing the face. Two enormous glossy eyes dominate: white sclera, dark pupils, a large main highlight plus a tiny second sparkle, three lashes on each upper lid. A pink polka-dot bow sits on the right ear. Below the eyes: rosy blush cheeks, a white muzzle, a small dark nose with a shine spot, a curved smile, and a pink tongue sticking out happily. Two little front paws are tucked under the chin.

## How each choice maps to the judging criteria

1. **Cuteness at first glance** — the baby-schema stack: oversized sparkling eyes, round head, floppy ears, small nose, blush cheeks, tongue out, paws tucked under the chin. One frontal portrait, so the cute hit lands immediately, before any detail is examined.
2. **Craft — composition, colour, detail** — symmetric, centred composition with the face filling most of the frame; warm palette (cream, peach, golden tan, brown, pink) with soft dark-brown outlines; details that reward a second look: double eye highlights, lashes, nose shine, tongue centre line, toe lines on the paws, polka dots on the bow, paw prints and hearts.
3. **Originality** — a hand-designed character, not a generic dog: the pink polka-dot bow, the forehead tuft, the paws-under-chin pose, and the paw-print-and-heart confetti background give it a distinct, memorable look.
4. **Fit to theme** — exactly one puppy, drawn by code, front and centre, with nothing else claiming the frame. No text, no props, no ambiguity about the subject.

## Technique

100% procedural PIL drawing: ellipses, polygons, arcs and rounded rectangles on a 2048×2048 supersampled canvas, downscaled to 1024×1024 with LANCZOS for smooth edges. No stock image, no generated image, no network, no extra files, no randomness — fully deterministic, same SHA-256 across runs.

## Verification

- `main.py` runs twice OK (including one genuine revision in the same session: rounded drooping ears, forehead tuft lowered inside the head, paws moved up to hug the chin), checked by eye on the rendered image.
- Grader simulation (`MAKEFUN_OUTPUT_DIR=... python3 -P -s main.py`) OK.
- Output: 1024×1024 PNG, 177,581 bytes (~173 KiB, under 1 MiB).
- Deterministic: identical SHA-256 across 3 runs (`06a114dafb91005f1df58e8db502cea5d706d4e04235b933f705b491c98f5c4d`).
