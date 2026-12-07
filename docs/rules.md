# Rules of the cut

The way this film is cut follows Anthropic's launch film for Claude Opus 5.5 ("Introducing Claude Opus 5.5",
20 seconds, published 2026-09-22): hard cuts only, and in every shot one arc that sits on the same line of the
frame, so that the picture changes at each cut and the line does not move.

We measured that film and took numbers from it. None of its pictures, sound or words are used here, and this
project has no connection with Anthropic.

## How it was measured

| What | With what |
|---|---|
| Where the cuts are | PostLumina, `scenes` analysis with `min_scene` 0.08 (the default of 1 s misses shots of a few frames) |
| A second opinion on the cuts | `tools/cuts.py`: the change of mean grey level from frame to frame |
| Where the arc is | `tools/arc.py`, run by `tools/measure_film.py` on the first, middle and last frame of each shot |
| Whether a shot moves | `tools/cuts.py`, `local_steps`: the largest change in any block of 30 x 30 pixels |
| Flashing, loudness | PostLumina, `run_qc` |

PostLumina's cut list and our own agreed on all 37 cuts, to the frame.

The arc is found automatically in 32 of the 37 shots that have one. Five shots needed a hint (the range of
heights to search), because a stronger edge elsewhere in the picture was picked first. On outlines that are
ragged or soft (fur, lace, leaves) the height of the top is known to about 1 % of the frame height; on clean
outlines to about 0.1 %.

## What the reference film does

1920 x 1080, 25 frames a second, 500 frames, 38 shots, 37 cuts.

| | Measured |
|---|---|
| Cuts | every one a hard cut on a single frame; no dissolves, no fades between shots |
| Height of the top of the arc | median 50.1 % of the frame height; 17 of 37 shots within 1 % of the half-way line, 30 within 2 %, the farthest 5.9 % away |
| Jump of the arc top across a cut | median 1.4 % of the frame height, nine in ten under 3.3 %, the largest 6.3 % |
| Arc top, left to right | median 49.5 % of the width, between 43 % and 55 % |
| Size of the arc | radius between 0.9 and 3.6 times the frame width, median 1.5: the arc always crosses the whole frame and leaves it at the sides, like a horizon. No shot shows a whole small circle |
| Direction | always convex: highest in the middle |
| Brightness across a cut | free. The mean level (0 to 255) jumps by 49 at the median cut and by 204 at the largest (25 to 229). PostLumina's QC found no flashing risk |

Shot lengths, in frames:

| Part | Shots | Lengths | Together |
|---|---|---|---|
| Opening, no words | 3 | 31, 26, 26 | 3.3 s |
| Middle, no words | 11 | 6 to 15, median 13 | 5.4 s |
| First word | 5 | 8, 10, 8, 11, 12 | 2.0 s |
| Second word | 5 | 8, 10, 8, 8, 11 | 1.8 s |
| Third word | 13 | 7, 6, 8, 8, 7, 8, 6, 7, 7, 7, 6, 5, 5 | 3.5 s |
| Title | 1 | 101 | 4.0 s |

- A word appears exactly on a cut and stays in place while the pictures under it change.
- Movement: all three opening shots move. Of the 34 shots between the opening and the title, 10 clearly move,
  6 barely move and 18 are stills. The longest shot without clear movement is 14 frames (0.56 s).
- The last shot ends on the picture the film opened with, so the film loops.

## Our rules

Format: 1920 x 1080, 25 frames a second. Shot lengths are whole frames.

Rules 1, 3, 5, 6 and 8 are taken from the reference. Rules 4, 7, 9 and 10 are where this film goes its own way:
its arc is a moon, not a horizon.

1. **Hard cuts only.** One frame the old picture, the next frame the new one.
2. **One convex arc in every shot**, the top outline of the subject itself. We pick subjects that have that
   shape by nature and do not ask the image model to bend anything.
3. **The line.** The top of the arc is at 50.0 % of the frame height and 50 % of the width.
   Tolerance after locking, measured on the finished shot: 0.5 % of the height (5 pixels) for a clean outline,
   1 % for a ragged one. A moving shot must hold this on its first, middle and last frame.
4. **Size: a moon, not a horizon.** The arc is the upper part of a round thing standing in the middle of the
   frame, like a moon rising from the bottom edge; where the bottom edge cuts it, it is about two thirds of the
   frame wide. Radius between 0.3 and 1.5 times the frame width. The reference keeps its arcs between 0.9 and
   3.6 widths. Our first list of pictures was framed like that, and most subjects could no longer be told
   apart from any hill or stone (see `docs/worklog.md`), so the thing now shows its upper half.
5. **Locking uses scale and shift only.** The source picture is cropped; it is never rotated, stretched or
   warped, and the crop is enlarged by at most 1.5 times. `tools/lock.py` works out the crop, PostLumina does
   the cropping. Where something stands on the top of the outline (the rim of a jar, a bird), the lock point is
   set by hand in `edits/lock-hints-*.json`. Where the arc sits too high in a picture for the 1.5 limit and the
   backdrop is one flat colour or an empty sky, the backdrop is continued upward by code (`tools/backdrop.py`),
   by at most a fifth of the picture height. Nothing of the subject is changed by this.
6. **Stills are short.** A shot longer than 15 frames (0.6 s) must move. Fire, smoke, steam, water and animals
   always move. Version 2 meets the first half only: it is made of stills, the three opening shots and the last
   shot move by a slow push towards the top of the arc, and steam, fire and smoke stand still.
7. **Words.** Three words over the three opening shots, each appearing on a cut: 어디에나 / 달이 / 뜬다
   ("everywhere / a moon / rises"). At the end the moon of the last shot pulls back and becomes the circle of ㅎ
   in the word 한국, which is drawn from lines and one circle (`tools/wordmark.py`). All lettering is drawn by
   code; no picture is generated with writing in it.
8. **Brightness** may jump freely across a cut, as long as PostLumina's QC reports no flashing risk on the
   finished film.
9. **Old and new take turns.** Things that are centuries old and things of today's Korea follow one another,
   so that a cut is also a step in time: never more than two old things or two new things in a row.
10. **One thing, one backdrop.** An object is shown close, in its real material, against a single flat colour:
    deep red, cobalt or indigo blue, ochre yellow, green, black, white or the cream of hanji paper. Places are
    shown as they are. Neighbouring shots do not share a flat backdrop colour.

## Structure of version 2

`edits/cut-v2.json`: 35 shots and the closing sequence, 494 frames, 19.8 s.

| Part | Shots | Frames each | Together |
|---|---|---|---|
| Opening: the moon, the moon jar, the moon balloon over Seoul. One word appears with each shot | 3 | 30, 25, 20, each with a slow push | 3.0 s |
| Middle: objects and places, old and new by turns | 14 | 12 | 6.7 s |
| Fast run: food, houses, faces, fire | 17 | 8 | 5.4 s |
| Last shot: a rocket leaves, slow push | 1 | 15 | 0.6 s |
| Closing: a whole moon pulls back and becomes the circle of ㅎ while 한국 is drawn | 1 | 100 | 4.0 s |

Version 1 had the same structure; what was corrected is in `docs/worklog.md`, and so are the subjects that
were made but left out, and why.

## How a version is checked

1. `tools/measure_film.py` on the finished file: the cuts fall on the frames of the edit list, and every shot
   meets rule 3.
2. PostLumina `run_qc` with `thorough`: repeated or dropped frames, black or frozen picture, flashing risk,
   levels, loudness.
3. The film is watched at normal speed with sound by a person. Steps 1 and 2 do not replace this.
