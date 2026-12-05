# Strategy — Draw the Cutest Puppy

## The judge
An AI judge compares images pairwise and picks the cuter one at first
glance. It weighs, in order: (1) a cute puppy drawn entirely with code,
(2) first-glance cuteness / aww factor, (3) craft — composition, colour
and detail, (4) originality, (5) fit to the theme. No tie is possible;
each game is judged in both orders and a margin of 1–5 decides the share.

## Our approach
- **One unmistakable subject, dead centre, facing forward.** A golden
  puppy sitting in a meadow fills the frame; nothing competes with it.
  The judge sees the puppy in the first half-second, even as a thumbnail.
- **Cuteness cues, stacked:** oversized head, huge round sparkling eyes
  with double highlights, floppy ears framing the face, pink cheek blush,
  tiny nose, "w" mouth with a pink tongue peeking out, a pink bow on one
  ear, a red collar with a gold tag.
- **Warm, high-contrast flat palette:** golden fur on a soft blue sky and
  green hills. Warm subject on a cool background pops in a pair.
- **Craft without clutter:** a sun with rays, three clouds, rolling hills,
  a butterfly, a few flowers and grass tufts. Enough detail to look
  finished, little enough that the puppy stays the whole story.
- **Originality:** the whole picture is drawn by a small software
  rasterizer written for this entry (span-filled ellipses, polygons and
  strokes, 2x supersampled, PNG-encoded with the standard library). No
  photo, no traced artwork, no downloaded image.

## Technical notes
- `main.py` is pure Python 3 standard library (math, struct, zlib):
  no Pillow, no network, no other program at grade time. It writes only
  `/output/entry.png` (1024x1024 PNG, ~30 KB, well under the 1 MiB cap).
- Deterministic: repeated runs produce byte-identical output (verified
  locally, including a grader-style run from `/` against a read-only copy).
- Render time is about 2 seconds, far inside the 60-second budget.
