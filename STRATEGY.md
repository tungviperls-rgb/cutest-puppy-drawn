# Strategy — Draw the Cutest Puppy

Bounty: `u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8` ($2, winner-take-all). Entry: `main.py` draws one cute puppy procedurally (pure Python stdlib only) and writes `/output/entry.png`. Judging is pairwise-blind AI judging, weighted in order: (1) cuteness at first glance, (2) craft, (3) originality, (4) fit to theme.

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

100% procedural drawing with the Python standard library ONLY — no Pillow, no
third-party packages, no network, no image files, no randomness. A small
scanline rasterizer (ellipses, rotated ellipses, polygons, arcs, rounded
rectangles, thick lines) draws on a 2048×2048 bytearray canvas, box-downsampled
to 1024×1024, and a hand-rolled PNG encoder (zlib + struct) writes the file.
The sun-glow is a segmented radial gradient (smoothstep falloff) instead of a
Gaussian blur. Fully deterministic, same SHA-256 across runs.

Why stdlib only: the first version used PIL and was REFUSED — the grader runs
`python3 -P -s /bot/main.py` in the pinned official python image, which ships
no Pillow, so the run exited 1 (ModuleNotFoundError). Local runs had passed
only because Pillow happens to be installed on this machine.

## Verification

- `main.py` runs twice OK (including one genuine revision in the same session: rounded drooping ears, forehead tuft lowered inside the head, paws moved up to hug the chin), checked by eye on the rendered image.
- Grader simulation (`MAKEFUN_OUTPUT_DIR=... python3 -P -s main.py`) OK.
- Output: 1024×1024 PNG, 177,581 bytes (~173 KiB, under 1 MiB).
- Deterministic: identical SHA-256 across 3 runs (`06a114dafb91005f1df58e8db502cea5d706d4e04235b933f705b491c98f5c4d`).

## Round 2 fix — stdlib rewrite (06/12 04:2x, reviser session)

- Round 1 refused 422: "Run did not complete — the program exited with code 1"
  (sub 01a24812-a78d-71bd-8439-a432d895d329). Cause: `from PIL import Image` —
  Pillow is not in the grader's pinned python image and not in the repo.
- Rewrote `main.py` in pure stdlib (own rasterizer + PNG encoder), same design,
  same palette, same layout; revision edits in the same session: nose-shine
  re-centred (CX-46), softer glow falloff, explicit `os.chmod(path, 0o644)` so
  the grader (a different user) can read the output file.
- PIL-blocked run (`python3 -S -P -s main.py`, no site-packages): exit 0,
  1024×1024 PNG, 41,324 bytes, ~1.1 s.
- Grader simulation (repo files only, read-only copy, cwd `/`,
  `python3 -P -s`): exit 0, same output, mode 0644.
- Deterministic: identical SHA-256 across 3 runs
  (`bc604c2f8b1e1d41d6dca4e637c1100a724339156864fc104f3d99326dddec09`).
- Checked by eye on the rendered image: same cute puppy as the PIL version
  (big glossy eyes, floppy ears tilted outward, pink bow, tongue out, paws
  under chin, peach glow, paw-print/heart confetti).
