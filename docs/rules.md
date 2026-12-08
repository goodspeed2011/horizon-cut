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

These are the rules of version 3. Rules 1 to 5, 7, 8 and 12 are taken from the reference. Versions 1 and 2
went another way on rule 4 (their arc was a moon, the upper half of a round thing on a flat colour) and were
made of stills; what came of that is in `docs/worklog.md`.

1. **Hard cuts only.** One frame the old picture, the next frame the new one. The one exception is the end:
   the last 30 frames dissolve into the frames that come just before the first frame of the film, so that the
   film runs into its beginning.
2. **One convex arc in every shot**, the top outline of the subject itself. We pick subjects that have that
   shape by nature and do not ask the image model to bend anything.
3. **The line.** The top of the arc is at 50.0 % of the frame height and 50 % of the width. Tolerance on the
   finished shot: 0.6 % of the height (6 pixels) for a clean outline, 1 % for a ragged one. A moving shot must
   hold this through all of its frames.
4. **Size: a horizon.** The arc crosses the whole frame and leaves it at the sides, as in the reference.
   What tells the viewer what the thing is, is what stands on the horizon and behind it: the clasp and the
   cords of a drum, the welding arms over a car roof, the jars behind a jar.
5. **Locking uses scale and shift only.** The picture is cropped; it is never rotated, stretched or warped,
   and the crop is enlarged by at most 1.5 times. `tools/lock.py` works out the crop, PostLumina does the
   cropping. Where the trace follows the wrong edge, the range of heights to search is set by hand in
   `edits/lock-hints-*.json`. A clip is locked a second time on the frames that go into the film
   (`tools/clip_window.py --relock`), because the video model does not always leave the arc where the still
   had it.
6. **Every shot moves, and the camera never does.** Each shot is a run of frames from a clip that an
   image-to-video model made from the locked still. The prompt for a clip says what moves (steam, rain,
   sparks, a hand, light) and that the camera, the framing and the arc stay where they are. A run is taken
   only where the arc stays on the line.
7. **Words.** Three words, one at a time, each appearing on a cut and standing just above the line while the
   pictures change under it: 모든 것에는 / 저마다의 / 결 ("in everything / its own / grain"). They enter on
   film frames 218, 267 and 312, where the reference has its three words, and each grows a little while it
   stands; the last grows most. The film ends on 한국의 결 and then Korea. All lettering is drawn by code
   (`tools/titles.py`); no picture or clip is generated with writing in it.
8. **Brightness** may jump freely across a cut, as long as PostLumina's QC reports no flashing risk on the
   finished film.
9. **Old and new take turns.** Things that are centuries old and things of today's Korea follow one another,
   so that a cut is also a step in time.
10. **A thing in its place.** Every picture is a scene, lit and framed like a frame of a film: the wafer in the
    yellow light of the clean room, the jar in the rain with the other jars behind it. No object on a flat
    colour.
11. **People.** Hands, backs and silhouettes may appear. No face does, and nobody who could be recognised.
12. **Shot lengths** are the reference's, shot for shot (see the table above), with a last shot of 103 frames.

## Structure of version 3

`edits/cut-v3.json`: 38 shots, 502 frames, 20.08 s.

| Part | Shots | Frames each | Together |
|---|---|---|---|
| Opening: a royal tomb in Gyeongju at dawn, a moon jar, a silicon wafer | 3 | 31, 26, 26 | 3.3 s |
| Middle: old and new by turns, no words | 11 | 6 to 15 | 5.4 s |
| 모든 것에는 | 5 | 8, 10, 8, 11, 12 | 2.0 s |
| 저마다의 | 5 | 8, 10, 8, 8, 11 | 1.8 s |
| 결 | 13 | 7, 6, 8, 8, 7, 8, 6, 7, 7, 7, 6, 5, 5 | 3.5 s |
| End: the tomb at night; 한국의 결, then Korea; the last 30 frames dissolve into the dawn of the opening | 1 | 103 | 4.1 s |

## How a version is checked

1. `tools/measure_film.py` on the finished file: the cuts fall on the frames of the edit list, and every shot
   meets rule 3.
2. PostLumina `run_qc` with `thorough`: repeated or dropped frames, black or frozen picture, flashing risk,
   levels, loudness.
3. The film is watched at normal speed with sound by a person. Steps 1 and 2 do not replace this.
