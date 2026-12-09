# Work log

One entry per step or version: what changed, what it cost, what PostLumina ran, what was found.
Money is in US dollars and is the amount charged by the generation service; `costs/cost_log.jsonl` has every call.

## 2026-12-07 · Measured the reference film

**Cost:** $0

**PostLumina:** `scenes` analysis for the cut list; `run_qc`; contact sheets with `watch`

Measured the reference film (see `docs/rules.md`)

**Found:** 38 shots, 37 hard cuts, shortest shot 5 frames. PostLumina's cut list and `tools/cuts.py` agree on
every cut. No flashing risk reported. The `scenes` labels for still or moving shots were not reliable on shots
where only a small area moves, so movement is measured by `tools/cuts.py`

## 2026-12-07 · Wrote the gauges and the lock

**Cost:** $0

**PostLumina:** none

Wrote the gauges and the lock: `tools/arc.py`, `cuts.py`, `frames.py`, `measure_film.py`, `lock.py`,
`lock_recipe.py`

**Found:** The first version locked the top of the fitted circle; on an outline that is not a circle (a leaf)
that point is not on the outline, and the locked picture measured 9 pixels off the line. The lock now uses the
top of the traced outline

## 2026-12-07 · Lock test on three stills

**Cost:** $0

**PostLumina:** three `expression` jobs to take the stills; one `expression` job (crop, then scale to 1920 x 1080) with a different crop per picture in `items[].params`

Lock test on three stills

**Found:** Arc tops land at 540.2, 540.5 and 539.5 pixels for a target of 540.0. One job can crop every picture
differently

## 2026-12-07 · Short-shot test: shots of 5 to 14 frames

**Cost:** $0

**PostLumina:** `insert` (still to clip), `cut` with `accurate`, `join` with no transition, then our own
frame-by-frame check

Short-shot test: 5 to 14 frame shots

**Found:** Stills become clips of exactly 5, 8 and 14 frames. Cut clips hold exactly the source frames asked
for. Five silent clips joined: 37 frames, cuts on frames 5, 10, 18 and 23, constant 25 frames a second. Joining
clips that carry sound cut from a longer file gave a file with a frame rate that is not constant (38 frames in
40 frame slots), so the picture is assembled from silent clips and the music is laid in afterwards

## 2026-12-07 · Stutter test

**Cost:** $0

**PostLumina:** two `expression` jobs to make test clips with repeated frames; `run_qc` with `thorough`

Stutter test

**Found:** QC reports a clip with every sixth frame repeated ("Repeated frames (16.7% of moving frames)") and a
clip with every frame doubled; it reports nothing on the untouched clip

## 2026-12-07 · Candidate list v1: 31 subjects

**Cost:** $0

**PostLumina:** none

Candidate list v1 (`prompts/candidates-v1.json`): 31 subjects, 20 stills and 11 first frames of video shots

**Found:** Prompts are composed by `tools/prompt_sheet.py` so that the framing and the no-writing rule are
worded the same for every picture. Subjects whose outline could not be checked, or that carry politics, religion
or disputes over origin, were left out

## 2026-12-07 · Scoring page and a rules check for each picture

**Cost:** $0

**PostLumina:** none

Scoring page (`tools/score_page.py`) and a check of each picture against the rules in `tools/lock_recipe.py`

**Found:** The page shows the pictures one at a time in a shuffled order without file names and saves every
score at once. The lock recipe now reports, per picture, when no arc is found, when the arc does not cross the
frame like a horizon (radius under 0.9 frame widths) and when the crop must be enlarged more than 1.5 times

## 2026-12-07 · Comparison pictures: 12 subjects with Seedream 5.5

**Cost:** $0.36 (12 x $0.03)

**PostLumina:** `record_external_work` for the generation and for the arc check; `probe` on each picture; three
`expression` jobs (`xstack`) to tile the pictures four to a sheet for checking

Comparison pictures, stage A: 12 subjects from list v1 with Seedream 5.5 (`tools/gen_seedream.py`), 3840 x 2160
PNG, one try each

**Found:** No lettering and no people in any picture. Checked against what the real things look like, three are
drawn wrong: the haenyeo float is drawn as a curved tube over the float, the iron cauldron has a stepped lid and
a thin hoop across the picture, and the snowy jar stands in front of a white shape that is nothing in
particular. The arc check passes eleven; on the rock peak the arc is too tight (radius 0.84 frame widths). No
picture was made again: these are for comparing models, and the user scores them

## 2026-12-07 · First pictures looked at; list v1 thrown away

**Cost:** $0

**PostLumina:** none

Looked at the first pictures (12 from Seedream, 9 from the GPT image model, all from list v1) and threw the list
away

**Found:** The v1 framing asked for the arc to cross the whole frame like a horizon, so every subject was shown
so close that only an edge was left. A royal tomb became a plain green hill; a diver's float could not be told
from a buoy. The pictures also had none of the material and colour that make the reference look expensive.
Nothing from list v1 is in the film

## 2026-12-07 · List v2: what must stay visible

**Cost:** $0

**PostLumina:** none

List v2 (`prompts/candidates-v2.json`, 24 subjects): each entry now names what must stay visible so that the
thing is recognised (`recognise`), close-ups get one flat backdrop colour, and the look is asked for in one
fixed sentence

**Found:** Written, never generated: before any picture was made the idea of the film changed (next row). Kept
as a record

## 2026-12-07 · New idea and list v3: a moon rises everywhere

**Cost:** $0

**PostLumina:** none

New idea and list v3 (`prompts/candidates-v3.json`, 44 subjects and one whole moon for the ending): "a moon
rises everywhere". The arc is no longer a horizon but the upper half of a round thing in the middle of the
frame; old and new things take turns; the film ends on the word 한국 with the moon as the circle of ㅎ

**Found:** Facts about each new subject were looked up first. Left out because they could not be confirmed or
drawn truthfully: a silk lantern (two encyclopedias disagree on which colour is on top), the light trail of a
night rocket launch (in real photographs it is a straight line, not an arc), a fusion reactor's interior, a
curved screen (not recognisable without a brand)

## 2026-12-07 · Tools for the new framing

**Cost:** $0

**PostLumina:** none

Tools for the new framing: prompt wording v3 in `tools/prompt_sheet.py`; `tools/lock_recipe.py` now allows a
radius of 0.3 to 1.5 frame widths and takes a lock point set by hand; `tools/render_cut.py` and
`tools/wordmark.py` draw the lettered shots and the closing wordmark

**Found:** 113 tests pass. On a jar the automatic lock was 4 % of the width off centre, because the flat rim on
top has no single highest point; the hand-set lock point fixes it

## 2026-12-07 · Rehearsal: 12 pictures cut together

**Cost:** $0

**PostLumina:** `add_files`, then a `files` job (copy with hash check) to bring 13 pictures in; one `expression`
job (crop, scale to 1920 x 1080) with each picture's rectangle in `items[].params`; `insert` for nine clips of
12 frames; `join` with `transition` `none`; an `expression` job with `map: []` to drop the empty sound track
that `join` adds; `scenes` analysis; `run_qc` with `thorough`; `watch` for a contact sheet; three
`record_external_work` entries for the lock recipe and the two code shots

Rehearsal: the first 12 pictures of list v3 cut together with the closing sequence (`edits/cut-test12.json`),
283 frames

**Found:** 283 frames, constant 25 frames a second. QC flagged nothing but the missing sound. The `scenes` pass
found 11 of the 12 cuts and missed the one between the moon and the jar, two pictures of nearly the same
brightness; the cut is on the right frame. Two pictures had to be enlarged more than 1.5 times (1.51 and 1.64)
because the top of their arc is high in the picture

## 2026-12-08 · The pictures of list v3

**Cost:** $0 (subscription)

**PostLumina:** none (the files stayed in the maker's folder until they were chosen)

The pictures of list v3: 45 subjects, 69 files with the second and third tries, made with OpenAI's image model
through the image tool built into Codex (the tool does not say which model version). 65 files are 1536 x 1024

**Found:** The maker looked at every picture and made 14 subjects again once or twice, mostly because the top of
the arc came out in the upper third of the picture instead of at half height. Asking again with the same prompt
did not move it: in six subjects (propeller, archery target, mask, jar lid, stone figure, compact) it stayed in
the upper third in all three tries

## 2026-12-08 · Chose the pictures for version 1

**Cost:** $0

**PostLumina:** none

Chose the pictures for version 1. Every picture was locked and looked at as the frame the film would show, 60
frames on four sheets

**Found:** 35 of the 44 subjects are in. Left out: the ship propeller (one blade fills the frame and reads as a
brass dome), the pork on a cauldron-lid griddle (a dark dome in a dark room, the arc cannot be seen), the
snow-covered jar lid (arc top at 31 % of the height, so a 1.7 times enlargement, and the snowy yard behind it
cannot be extended), the stone arch bridge (1.85 times), the yut sticks (no arc at all). Left out for length and
for the turn-taking of old and new, though the pictures are good: the buncheong jar, the bowl of makgeolli, the
smiling roof tile, the gayageum

## 2026-12-08 · `tools/backdrop.py`: a flat backdrop continued upward

**Cost:** $0

**PostLumina:** none

`tools/backdrop.py`: continues a flat backdrop upward, so that a picture with a high arc is not enlarged past
the limit. The new rows take their colour from the top of the picture and their grain from the rows under it

**Found:** The first attempt repeated the top row and left vertical streaks in a grainy backdrop and a band
where a shaft of light touched the top edge; both are covered by tests now. 17 of the 35 pictures are extended,
by 11 to 124 rows of 1024. Without it the mask showed only its forehead and the stone figure only its hat. 127
tests pass

## 2026-12-08 · Version 1: 35 stills, no sound

**Cost:** $0

**PostLumina:** `add_files` and a `files` copy job for 24 more pictures; one `expression` job that crops and
scales 31 stills, 16 of them from the taller pictures of `tools/backdrop.py`; one `insert` job for 31 clips of
12 or 8 frames; `join` of 33 parts with `transition` `none`; an `expression` job to drop the empty sound track;
three `expression` jobs that each take one frame out of the film for comparison; `probe`, `scenes`, `run_qc`
with `thorough`, `watch`; four `record_external_work` entries (lock recipe, taller pictures, the two code shots)

Version 1 (`edits/cut-v1.json`): 35 shots and the closing sequence, 494 frames, stills only, no sound

**Found:** 494 frames at a constant 25 a second. QC: ready, the only note is the missing sound. Our own cut
finder found all 35 cuts on the expected frames; the `scenes` pass found 33 and missed two between pictures of
similar brightness (moon to jar, fire ring to fireworks). Three frames of the film differ from the renderer's
own frames by 2.2 to 3.6 levels of 255 on average, so the crop rectangles were applied as written. Removing the
sound track could not be done as a stream copy, so the picture was encoded twice. Looked at shot by shot: the
fire ring sat 3 % of the frame height above the line, because the trace had locked onto the inner edge of the
glowing band; in the pond picture a pillar of the pavilion carries a pale strip that could pass for a signboard;
the opening words were small for a phone screen

## 2026-12-08 · Version 2: version 1 with three corrections

**Cost:** $0

**PostLumina:** a `files` copy job for one picture; the `expression` crop job, the `insert` job, the `join` and
the `expression` job that drops the sound track, all run again into new folders; two `expression` jobs that take
one frame each; `probe`, `scenes`, `run_qc` with `thorough`; four `record_external_work` entries (lock recipe,
the two code shots, the contact sheet)

Version 2 (`edits/cut-v2.json`): version 1 with three corrections. The lock point of the fire ring is set by
hand on the outer edge of the band; the pond picture is the third try, in which the pavilion is mostly outside
the frame; the opening words are larger (7 % of the frame height instead of 5.5 %)

**Found:** 494 frames at a constant 25 a second, no sound track. QC: ready, the only note is the missing sound.
All 35 cuts on the expected frames by our own finder; the `scenes` pass again missed the same two. The fire ring
now measures 0.7 % from the line and the pond bridge 0.35 %. Three shots still measure 1.6 to 2.5 % off (the
najeon box, the archery target, the end of the moon jar shot); looked at by eye, their outer outline is on the
line and the trace has picked an inner edge (the pattern, the inside of the rope rim, the shoulder under the
jar's mouth). The pile of chillies is ragged and measures between 0.1 and 1.6 %. `docs/contact-sheet-v2.jpg` is
made from the film's own frames. Not done: nobody has watched it at normal speed yet

## 2026-12-08 · Version 2 turned down; version 3 starts again

**Cost:** $0

**PostLumina:** none

Version 2 was watched and turned down: far from the reference and without life. A row of objects on flat
colours, nothing moves, the lettering is plain. Version 3 starts again from the measurements: the arc is a
horizon across the whole frame, every picture is a scene with a place and light, every shot moves, the words are
set in a serif, there is sound

**Found:** The measurements of 12-07 were read again for what versions 1 and 2 had missed; `docs/rules.md` has
the rules that came out of it

## 2026-12-08 · List v4 and its pictures

**Cost:** $0 (subscription)

**PostLumina:** `add_files`, then a `files` job (copy with hash check) to bring the 38 pictures in

List v4 (`prompts/candidates-v4.json`, 44 subjects) and its pictures, made with OpenAI's image model through the
image tool built into Codex. 38 pictures were chosen (`media/stills-v4/`)

**Found:** A subject stays only if it is recognised at a glance in the frame the film shows: what stands on the
arc and behind it has to say what the thing is. Each entry of the list therefore names what must stay visible
(`recognise`) and what the picture must not turn into (`avoid`)

## 2026-12-08 · Lock of the 38 pictures; the start frames

**Cost:** $0

**PostLumina:** `expression` jobs (crop, scale, PNG out)

Lock: `tools/lock_recipe.py --arc horizon` on the 38 pictures (`edits/lock-v3.json`), with the range of heights
to search set by hand for four of them (`edits/lock-hints-v3.json`). Each crop is cut and scaled to 1920 x 1080:
the start frames (`media/start-frames/`)

**Found:** In four pictures a stronger edge was traced first (a heap of cabbage behind the bowl, a window frame
behind the fan). PostLumina's `crop` tool takes video only, so stills go through an `expression` job

## 2026-12-08 · Three image-to-video models compared on one start frame

**Cost:** $1.69 ($0.20, $0.28, $1.21)

**PostLumina:** none (the clips are entered with `record_external_work`)

Three image-to-video models compared on one start frame, the pot of ramyeon: Veo 3.1 Lite, Kling 4.0 Flash,
Seedance 2.5 Flash

**Found:** Veo 3.1 Lite kept the framing and the arc, was the only one of the three run at 1920 x 1080 (Kling
4.0 Flash gives 1280 x 720, and Seedance was run at that size to keep its price down) and cost least. It was
chosen, and its clip of this shot is the one in the film

## 2026-12-08 · Movement, first list: 37 clips and two retakes

**Cost:** $7.50 + $0.50

**PostLumina:** `add_files` for the clips

Movement (`prompts/motion-v1.json`): 37 more clips with Veo 3.1 Lite, four seconds each and six for the last
shot; then two retakes

**Found:** Every clip was looked at on a sheet with its first, middle and last frame and the line drawn in: the
arcs hold and the things stay recognisable. One request lost its connection while its clip was being made; the
clip was collected afterwards by the address of its request (`--collect`). Retakes: the wafer, with a prompt
that holds the wafer still and moves only the light; and the tomb at night, whose first take came back with
scratches, dust and stars fading in and out. The prompt had asked for film grain. It now asks for a clean
picture, and grain is put over the whole film once, at the end

## 2026-12-08 · Sound: four recordings laid on the cuts

**Cost:** $0.16

**PostLumina:** `loudness` with `measure_only`

Sound: four recordings from Lyria 3 (a gayageum, a janggu, a jing, a quiet background), cut into single strokes
and laid on the cuts by `tools/sound.py` from the score `edits/sound-v1.json`. Two mixes; the second, with a
quieter background, is in the film

**Found:** -17.2 LUFS, true peak -1.0 dBTP, loudness range 7.1 LU. No tool used here can say whether the music
is good: a person has to listen

## 2026-12-08 · The frames of each shot

**Cost:** $0

**PostLumina:** none

The frames of each shot (`tools/clip_window.py`): from every clip the run in which the arc stays where it is and
the most happens; then the arc read again inside that run

**Found:** A pass over all clips takes about 22 minutes. Readings were misled where something bright crosses the
arc: a stream of milk, splashes of rain, a dyke behind a heap of salt. The tool now searches near the line only
and goes by movement where it reads no arc, and a crop is written only for a shot that was looked at. Seven
shots carry a height correction: six are enlarged 1.02 to 1.05 times, one 1.18 times

## 2026-12-08 · Assembly of version 3

**Cost:** $0

**PostLumina:** One `expression` job takes the run of frames out of 37 clips: one graph, each clip's frame
numbers and crop in `items[].params`. One `expression` job makes the last shot, which dissolves into the frames
before the first (`xfade` with a second input). `join` of the 38 shots, `transition` `none`. One `expression`
job lays the lettering layer over the film, puts grain over everything and takes the sound from a third input

Assembly of version 3 (`edits/cut-v3.json`): 38 shots, 502 frames, 20.08 s, with the graphs of
`tools/film_graph.py`

**Found:** The first plan was one graph for the whole film; an `expression` job takes at most four inputs, so
the film is made in three steps. Graphs with positional options were refused, so every option is named. A layer
written to the system's temporary folder could not be brought in; layers are written inside the project. The
steps were tried on five shots first. `join` checked its 37 cuts and found nothing to look at

## 2026-12-08 · Checks and four rounds of corrections

**Cost:** $0

**PostLumina:** On each assembly: `scenes` (`min_scene` 0.08), `loudness`, `run_qc` with `thorough`. For the
corrections: four `expression` jobs for eight shots, four more `join` and finishing jobs, `files` jobs that
renamed the earlier assemblies and moved their contact sheets out of `docs/`

Checks and four rounds of corrections

**Found:** First assembly, looked at frame by frame: the arrow of the archery shot ran through the word standing
on it, and the white word was weak in front of a paper window. The archery shot changed places with the rocket
shot, where the word stands in front of a hillside, and the halo under the lettering went from 0.22 to 0.5.
Second assembly, measured with `tools/measure_film.py` and looked at round the line at full size: the straw rim
of the target sat 10 px above the line and the lid of the jar about 24 px. Both got a height correction. Third
assembly, read once more against rule 3: the wafer rose by about 9 px in the second half of its shot. Read frame
by frame, its clip shows the wafer rising between frames 20 and 54 and steady after that, so the shot now takes
frames 66 to 91. Fourth assembly, with the first and the last frame of every shot enlarged round the line
(`tools/contact_sheet.py --strip --ends`): three more shots crept during their run, the video model moving in
slowly on its subject. The celadon sat 4 to 8 px above the line, the top edge of the screen 8 to 11 px above it,
the cloud under the rocket 5 to 6 px under it. `tools/measure_film.py` had read 1 to 5 px for the screen: it
followed the picture on the screen, not the frame round it. Each of the three got a height correction and now
stays within 2 px of the line. The fifth assembly is the film (`renders/cut-v3.mp4`): `scenes` finds the 37 cuts
on the frames of the edit list, and QC reports no flashing risk, no repeated or dropped frames and no black or
frozen picture. QC's two remarks are about the sound. It reads the drum strokes at 8.72 s, 10.68 s and 12.48 s,
where the three words enter, as clicks; looked at sample by sample, each stroke rises over several milliseconds
without a jump. And the film is 3 dB quieter than web video usually is. Both are left as they are until a person
has listened

## 2026-12-08 · A fourth image-to-video model tried: HappyWan

**Cost:** $0.20

**PostLumina:** `add_files` for the clips; one `expression` job that puts the clip in use and the new one side
by side, whole picture above and a part at full size below. A first try with the four-second clip as the job's
item failed its check: the picture stops with the shorter clip and the job expected four seconds. With the
two-second clip as the item it passed

A fourth image-to-video model tried on one shot, the wafer: HappyWan at 1280 x 720, two clips of two seconds
from the same start frame, the second with that frame given as the last frame too (`tools/gen_video.py --model
happy-wan-720p`, `--end-same`)

**Found:** Read frame by frame with `tools/arc.py`, in pixels of a 1080-high picture. Start frame only: the top
of the wafer rises 33 px in two seconds; the clip in use rises 31 px in four, and the first take of that model
156 px. Same first and last frame: the top stays within 0.4 px, but nothing in the picture moves, it is a still
of two seconds. Enlarged to 1920 x 1080 the new clip is softer than the one in use. Its light sweeps more
smoothly. The price list gives this model one price, the second at 480p; a second at 720p is billed as two, and
the script counts it so. Nothing in the film was changed

## 2026-12-08 · A fifth image-to-video model tried: Seedance 2.5

**Cost:** $1.89

**PostLumina:** `add_files` for the clip; `watch` on nine moments of it; one `expression` job that puts the clip
in use and the new one side by side, whole picture above and a part at full size below, with the four-second
clip in use as the job's item; `watch` on the result

A fifth image-to-video model tried on the same shot, the wafer: the full Seedance 2.5 model at 1280 x 720, one
clip of four seconds from the start frame (`tools/gen_video.py --model seedance-720p`)

**Found:** Read frame by frame, in pixels of a 1080-high picture. The top of the wafer sinks 6 px in four
seconds and nothing else in the picture shifts: the steadiest of the models tried (the clip in use rises 25 to
31 px, depending on the reading). The circle fit of `tools/arc.py` jumped 10 px near the end of the clip, where
a glare lies on the rim. A second, one-off reading, the row where the background meets the rim in a band of
columns round the top, shows no jump there; on the other two clips it comes within 6 px of the fit. But the
light does the wrong thing for this shot: a white glare crosses the wafer and the rainbow fades, and by the
middle of the clip the dies are a dull magenta, while the clip in use keeps its colours to the end. It is also
the softest of the three: 3 Mbit/s as delivered, against 10 for the fourth model at the same size and 20 for the
clip in use at 1920 x 1080. The price list gives this model a price per thousand tokens; its page gives $0.473 a
second at this size, a little more than the frame size comes to, and the script counts the larger figure.
Nothing in the film was changed

## 2026-12-08 · A file for posting: version 3, louder

**Cost:** $0

**PostLumina:** `watch` on 40 moments of the film; `loudness` with `measure_only` before and after; one `audio`
job (`gain` 3.25, `limit`, ceiling -1.5 dBFS, the original sound file as `replace`, 256k), the picture copied;
`run_qc` for the use it is meant for; a `files` job to move it beside the film

A file for posting, `cut-v3-x.mp4`: version 3 with the same picture and the sound 3.25 dB louder. Before it,
every shot of version 3 was looked at once more, one frame from the middle of each

**Found:** -17.2 LUFS before, -14.1 after, true peak -1.5 dBTP, range 7.1 LU before and 6.7 after. Counted on
the sound file: only seven strokes rise above the level where the limiter starts, 0.06 % of the running time, so
it touches little else. QC passes format and loudness and again reads the strokes on three cuts as clicks.
Nobody has listened to either file yet. The look through the shots changed nothing: the small figure in the tea
field wears a wide-brimmed straw hat, as the prompt asks, though at that size it can be read as a cone

## 2026-12-08 · Version 4: new order, grades, push-ins, new score

**Cost:** $0

**PostLumina:** one `expression` job for 34 shots, each clip with its own `vignette` and `eq` numbers; three
more for the pushed shots (`zoompan` on the picture enlarged twice) and one for the last shot with its dissolve;
`join`; one `expression` job for lettering, grain and sound; `run_qc` for X on both films; one `audio` job for
the posting file (`gain` 5.1, limiter at -1.5 dBFS, the sound file as `replace`); `loudness` with
`measure_only`; `watch` on 12 moments; one `files` job that moved the two films to `renders/`. The lettering
layer and the sound come from `tools/titles.py` and `tools/sound.py` and were entered with
`record_external_work`

Version 4. The maker rejected version 3 for lacking tension and momentum. Measured against the reference film,
three things were short: the arc itself stood still in the opening shots (0 to 1 px a second; the reference
pushes in at about 10 % a second in its first shot); neighbouring shots were alike (colour jump at a cut, median
19.7 against 32.0; lightness 8.1 against 19.3); the sound had 12 % of its energy below 120 Hz and rose 6.3 dB
from its first third to its last (reference: 8.4). Changes, all without new generation: a new order of the same
shots on the same cuts (`tools/cut_contrast.py --arrange --stretch 2 --alike 25`); a grade per shot and slow
push-ins on the three opening shots and the last one (`grade` and `push` in `edits/cut-v4.json`, written out by
`tools/film_graph.py`); a new score (`edits/sound-v2.json`: a low drum stroke on every cut, light strokes
between the cuts, a held low E, a rush of noise into the title; `tone`, `rush` and `bright` are new in
`tools/sound.py`); a line in English on the end card

**Found:** `renders/cut-v4.mp4` and, for posting, `cut-v4-x.mp4` (-14.9 LUFS, true peak -1.4 dBTP; the limiter
works 0.34 % of the time, on the strokes of the last run). Measured on the film: colour jump at a cut 33.4
(median), lightness 18.6, one cut under 15, no two neighbours of one kind; the opening shots push in at 6.2, 4.8
and 5.0 % a second and the top of the arc stays on the line; sound: 61 % of the energy below 120 Hz, 8.9 dB from
the first third to the last, strokes on 33 of 37 cuts (a count later found unreliable: see 2026-12-09). Still short of the reference: the lightness of the shots
spreads 14.4 against 21.2, the level of the sound spreads 16.4 dB against 25.6, and from the fourth shot to the
title the arcs still do not move, which needs new clips. QC reads the stroke on the title cut (15.96 s) as a
click. The sound was balanced by measurement; nobody has watched or listened to this version yet

## 2026-12-08 · `tools/beat.py`: a gauge for keeping time

**Cost:** $0

**PostLumina:** none

A gauge for keeping time, `tools/beat.py`: where the cuts of an edit list fall on a beat, which beat fits a list
of cuts best, and on how many beats and cuts the sound strikes

**Found:** Version 4 had a stroke on almost every cut and still no pulse: its cuts were on the frames of the
reference film, and the best beat for them puts 43 % on a beat or half beat (24 % for cuts that fall anywhere).
The sound of the reference film, read the same way, has 111 strokes before its title and no steady beat either
(35 % against 26 %). A film cut to a beat is therefore our own choice, not something taken from the reference

## 2026-12-08 · Two more recordings: barrel drum and small gong

**Cost:** $0.12 (3 x $0.04; one request was refused and is counted)

**PostLumina:** `add_files`; read with our own gauges

Two more recordings from Lyria 3 (`prompts/sound-v2.json`, `tools/gen_music.py`): a barrel drum (buk) and a
small gong (kkwaenggwari)

**Found:** The first wording for the drum was turned down by the content check of the service (words such as
"boom and die away" and "cracks of the stick"); a plainer wording passed. The drum has deep strokes from 6.3 s
on (strongest at 58 to 70 Hz, most of the energy below 120 Hz); the gong sits between 500 and 2000 Hz with muted
strokes that die in a tenth of a second and one open stroke

## 2026-12-08 · Movement, second list: 9 clips with one strong movement

**Cost:** $1.80 (9 x $0.20)

**PostLumina:** `add_files`; `watch` (a sheet of each clip, single frames at 1024 px for the tiger)

Movement, second list (`prompts/motion-v2.json`): 9 clips with Veo 3.1 Lite, four seconds each, for shots that
stood still (a frame-to-frame change below 3 grey levels). Each asks for one strong movement of the thing on the
arc with the camera locked. In two of them the picture itself moves and the object holds still: the eyes of a
painted tiger, the inlaid cranes of a celadon bowl

**Found:** 8 of 9 are in the film: the sun breaking over the mound, colour bands running over the wafer, sparks
at the propeller, mist over the tea field, the turning hat, milk poured over shaved ice, the tiger, the cranes.
The jar was turned down: its glaze came off in white flakes and its arc drifted 44 px. The hat's arc starts to
rise after half a second, so its shot takes the first 16 frames. In the tiger clip the eyes roll and the bird
flaps; the lines of the painting hold from frame to frame, and the arc stays within 3 px

## 2026-12-08 · Version 5: cut to a beat

**Cost:** $0

**PostLumina:** six `expression` jobs for the shots (32 clips in one, each with its own numbers; one each for
the five pushed shots; one for the last shot with its dissolve), two more for shots done again; `join` twice;
one `expression` job for lettering, grain and sound; `run_qc` for a master and for X; `loudness` with
`measure_only`; one `audio` job for the posting file (`gain` 3.4, limiter at -1.5 dBFS, the sound file as
`replace`); `watch` on 19 moments of the film and on the frames round a flagged moment; a `files` job that moved
both films to `renders/`. Lettering and sound are made by our own code and entered with `record_external_work`

Version 5. The maker found that version 4 kept one pace from start to end, that every shot went by too fast, and
that the music did not sound Korean; then asked for old and new together, and said the eyes of the tiger were
the most interesting thing in the film. The edit list `edits/cut-v5.json` names a beat (16 frames, 93.75 a
minute; 39 beats, 624 frames, 24.96 s) and every cut is on a beat, a half beat or a quarter. Shots are held or
hurried: the opening for 4, 2 and 2 beats, six shots of a beat, four of half a beat, the tiger for 2 beats with
a push toward its eyes, more shots of a beat with the tea field held for 2, then eight of half a beat and eight
of a quarter into the title. The order was arranged again inside places of equal length
(`tools/cut_contrast.py`). The score `edits/sound-v3.json` is written in beats: a kick drum, a bass, claps, hats
and a snare made in code (`drum`, `bass` and `dry` are new in `tools/sound.py`) under a zither riff put together
from single recorded notes, the barrel drum, both gongs and the hourglass drum; the beat stops for the tiger and
the last eighth before the title is left empty

**Found:** Shots of 16 frames or more: 17 of 37 before the end card (version 4: 3); the shortest are 4 frames.
Cuts: 25 on a beat, 8 on a half beat, 4 on a quarter. Sound: a stroke on 30 of 33 beats, 31 of 32 half beats and
36 of 37 cuts; steadiest pulse 0.81 (version 4: 0.33). Colour jump at a cut, median 34.6; lightness 21.9. Master
-17.2 LUFS; posting file -14.0 LUFS, true peak -1.2 dBTP. The zither notes are within 5 cents of standard pitch,
so the bass made in code is in tune with them. Two mistakes found by measuring the joined film: the wafer shot
had kept the crop of its earlier take and its arc sat 17 px low (done again without the crop, joined again); the
first run of the lettering stopped at frame 288 on a wrong font path and left a file that is not used. QC flags
two things, both looked at: a "stray shot" at 11.16 s, which is the bird in the painting folding its wings in
two frames, and a "click" at 10.24 s, which is the gong on the cut to the tiger. The music was balanced by
measurement; nobody has listened to it yet

## 2026-12-08 · Version 6: the jar turns

**Cost:** $0

**PostLumina:** two `expression` jobs for the jar (a first at 50 px a second with a start of 1.04, then the one
used: `rotate`, `overlay` with expressions for where the turned copy goes, a mask from `geq`, `maskedmerge` and
`zoompan` in one graph, 17 seconds each); `join`; one `expression` job for lettering, grain and sound; one
`audio` job for the posting file; `run_qc` for a master and for X; `loudness` with `measure_only` on both;
`watch` on the shot and on the opening of the film; a `files` job that moved both films to `renders/`

Version 6. The maker approved the direction of version 5 as a clear improvement and asked whether the half circle should turn. Measured shot by
shot in the reference film (how fast the picture above and below the mid line slides and grows): it moves that
way only in its opening. Its first shot grows by about 10 % a second; in its second the surface under the arc
slides 44 px a second while the background holds; its third slides as a whole at 50 px a second; 33 of its 38
shots are held. In version 5 the three opening shots only grew (2.5 to 4.8 % a second) and none turned. One shot
was changed: the moon jar of the second shot turns. `tools/film_graph.py` has a new field for it, `turn`: what
lies under the arc turns about the centre of the arc's circle, so the outline stays where it is and the glaze
slides along it, while the room behind the jar is left alone; a push may now start from a picture already
enlarged (`from`), which keeps the edges of the turned picture out of the frame, and the tool refuses a turn
whose edges would show, at whichever frame and side. The edit list is `edits/cut-v6.json`: version 5 with the
jar turning at 80 px a second. Lettering and sound are the files of version 5, because no cut moved

**Found:** In the shot the glaze just under the top of the arc slides 84 px a second to the right (80 from the
turn, the rest from the push); the jars on the shelf behind move as in version 5 (22 px a second, from the push
alone). The top of the arc is at 0.5005 to 0.5008 of the height in every frame read. No black at the edges, and
no seam where the turned part meets the rest: the step from ring to ring inside the outline is the same in the
most turned frames, in the unturned one and in version 5. Outside the 32 frames of the jar the film is version 5
frame for frame (mean difference 0.08 grey levels). Cuts on the beat, strokes and loudness as in version 5
(master -17.2 LUFS; posting file -14.0 LUFS, true peak -1.2 dBTP); QC flags the same two things. Limits: the
light on the jar turns with its glaze, where a real jar on a wheel would keep its highlights in place; over 1.3
seconds and about 100 px this does not show. Only a clean round outline can be turned this way, so the burial
mound of the first shot (mist drifts across its outline) and the wafer of the third (a hand holds it) were left
as they are. The first test file of the jar is not used

## 2026-12-08 · Version 7: a score written from the books

**Cost:** $0

**PostLumina:** two `audio` jobs that put the new sound on the film of version 6 without touching its picture
(one as it is for the master, one 3.1 dB louder with the limiter at -1.5 dBFS for posting); `loudness` with
`measure_only` on the sound and both films; `run_qc` for X; a `files` job that copied both films to `renders/`.
The sound is built by our own code and entered with `record_external_work`

Version 7: the picture of version 6 with a new score, `edits/sound-v4.json`. The maker asked why the music was
chosen and whether it was Korean enough. Our answer was no: the score of version 5 had the instruments and not
the playing. Its rhythm was a straight four with claps on two and four, and its zither riff was a major
pentatonic scale put together from notes whose pitch never moves, which could be from several countries. Three
things were changed. The rhythm: where the cuts fall on whole beats, the hourglass drum plays a cycle of four
beats of three in the manner of jajinmori (both heads on the first beat, the low head on the others, the stick
just before the fourth, a roll of stick strokes into the next bar), and hats, kick and bass swing with it; where
the cuts go to half and quarter beats the drum and the beat go to two to a beat, in the manner of hwimori. The
mode: the zither holds E straight, shakes the B below it wide, and breaks a tone above from G down to F sharp;
the bass keeps to E, B, A and D, and the quiet background is used as recorded, where it holds the same tones.
The left hand: `tools/sound.py` can now bend a single note (`bends`: a fall, a start from above, a shake), which
is what makes a shaken and a broken tone out of a recorded one. Before writing, the count of jajinmori (four
beats of three) and its strokes, and the shaken and broken tones, were checked against reference works

**Found:** In the two grooves the strokes fall on beats and thirds of beats; in the fill before the tiger and in
the run to the title, on quarters; a stroke on 36 of 37 cuts. Level of each voice at its own strokes against
everything else sounding then: zither +0.3 dB, drum strokes -6 to -8 dB, kick -0.7 dB, clap -10 dB (version 5:
zither +1.4, kick +1.6, clap -5.8, the drum only as three accents). Master -16.9 LUFS, loudness range 10.6
(version 5: 7.5); posting file -14.1 LUFS, true peak -1.2 dBTP. The picture stream of both files has the same
checksum as version 6. QC flags the same two things as before. Whole suite: 275 tests. Limits, said plainly:
nobody has listened to it, it is put together from measurement and from what is known of this music; a bend made
by reading a recording faster and slower is not a hand on a string; there is still no wind instrument and no
voice. A first balance of the sound (`v7-sound.wav`) had the zither 2 dB behind the beat and is not used.
**Rejected by the maker on listening: mechanical, monotonous percussion.** A drum stroke on every beat, each the same
recorded stroke at the same force, and a zither that keeps to three tones are correct by the book and dull to
the ear. The score is kept as a record and is not used; version 6 stands

## 2026-12-08 · Version 8: a folk-song tune on the score of version 6

**Cost:** $0

**PostLumina:** two `audio` jobs that put the new sound on the film of version 6 without touching its picture
(posting file 5.1 dB louder with the limiter at -1.5 dBFS); `loudness` with `measure_only`; `run_qc` for X; a
`files` job, planned first, that copied both films to `renders/`. The sound is built by our own code and entered
with `record_external_work`

Version 8: the picture of version 6 with the score `edits/sound-v5.json`. The maker heard version 7 and found it
weaker than version 6, mechanical and unmusical, asked whether there is a standard for good music, and said
that the music must be known as Korean on first hearing and must have a soul. The standard we now put a score
through before it goes out: a tune that can be hummed, with a rise and a place to come home to; a pulse that is
not the same stroke at the same force every time; an arc with a build, a peak and an ending; sounds that do not
ring false; and a place it is plainly from. The score of version 7 failed the first two: its zither went back
and forth on three tones and its drum struck every beat alike. So the score of version 3, which the maker had
accepted, is taken again with one thing changed: the zither plays the refrain of the folk song Arirang once
through, one bar of the song on each four-beat stretch of the film. Bars 1 and 2 stand alone over the opening,
the beat comes in with bar 3 where the tune is highest, the long first tone of bar 5 is the stop on the tiger,
bar 8 comes home four beats before the title, the strings run upward and the same tone falls on the title. The
tune was taken from a written score (9/8, three beats of three to the bar) and each bar given four straight
beats with the lengths in proportion, so drums and bass stay exactly those of version 3

**Found:** Read back from the built sound, every one of the 34 tones of the tune is the tone of the written
score, within 12 cents. The zither stands against the rest as in version 3 (opening +4.2 dB, grooves +1.0 and
+2.7 dB; version 3: +3.9, +0.7, +1.5). A stroke on 29 of 33 beats, 31 of 32 half beats and 36 of 37 cuts. Sound
-18.9 LUFS; posting file -14.1 LUFS, true peak -1.1 dBTP. The picture stream has the checksum of version 6. QC
flags the same two things as before. Limits: we cannot hear it; single plucked notes laid on beats give the
tune, not yet a performance; the lilt of the 9/8 is straightened to four

## 2026-12-08 · Version 9: three whole pieces from music models

**Cost:** $0.56 for five pieces, $0.15 for three listenings, $0.20 for two pieces of a second round that was
stopped

**PostLumina:** three `audio` jobs that put each sound on the film of version 6 without touching its picture
(3.9 to 7 dB louder, limiter at -1.5 dBFS); `loudness` with `measure_only`; `run_qc` for X on the three films;
`listen` on the three, which found no speech in them; one `audio` job with `container: mp3` that took the sound
out of each film for the listening test; a `files` job that copied the films to `renders/`. Generating the
pieces and building the sounds are entered with `record_external_work`

Version 9, three candidates (a, b, c): the picture of version 6 with a whole piece of music made by a music
model and laid on the film's beat. The maker found version 8 no improvement on version 6, said this direction
should be left, and asked whether a modern pop score, or one that goes from the old to pop, could be done:
judged as a producer would, with references looked for first. Five pieces were asked of three hosted music
models (`prompts/sound-v3.json`): two on a dark riff of the low zither over a hip-hop beat, two on a bright
pentatonic hook of the high zither over a pop beat, one with the lengths of its sections given. A new gauge,
`tools/pulse.py`, reads the tempo of a piece, its first beat, its bars and what each beat holds.
`tools/sound.py` got a `span` layer that lays a stretch of a piece on a stretch of the film's beats, tuned by
the few cents that make the two beats equal. Three pieces were laid on the film this way
(`edits/sound-v6-a.json`, `-b`, `-c`), each in four or five stretches, so that the entry of the beat, the stop
on the tiger and the closing accent fall where the picture has them

**Found:** The pieces came out at 92.0 to 95.0 beats a minute for the 94 asked. Two were steady to within 5 ms;
the third lay up to 10 ms off one line from part to part and was laid part by part. They were tuned by a third
of a semitone at most. On the films a stroke falls on 36, 37 and 36 of the 37 cuts and the beat reads back as
93.7 to 93.9 a minute; about -14 LUFS, true peak -1.1 to -1.4 dBTP; the picture stream has the checksum of
version 6. QC no longer reports the click at the cut on the tiger. Then a listening model
(`fal-ai/audio-understanding`) was given each sound and asked, without being told anything, what it heard. The
two dark ones it took for music of the Middle East and named the oud; the bright one for East Asian, Chinese or
Korean. All three sounded to it like professionally produced records. **The maker rejected all three and asked
for a real reference to follow.** A second round with Korean percussion and shouts (`prompts/sound-v4.json`) had
been started on our own; the maker stopped it after two of its three pieces, rightly: it was another guess.
Version 6 stands

## 2026-12-08 · Version 10: the picture of version 6 with a voice

**Cost:** $0.42 for two pieces, $0.32 for six listenings (the two references, version 6, a piece of the stopped
round, the chosen piece, the finished film)

**PostLumina:** On the two references: `scenes` with `beats` (it read 89.6 a minute for the teaser and marked it
not usable, and half the tempo of the other), `loudness`, `watch` as a sheet, `listen`, and a `cut` job with
`container: mp3` for the excerpts. On our film: one `audio` job that put the sound on the film of version 6
without touching its picture (4 dB louder, limiter at -1.5 dBFS); `loudness` with `measure_only`; `listen` in
Korean on the two pieces and on the film; `run_qc` for X; `cut` to mp3 for the listening test; a `files` job,
planned first, that copied the film to `renders/`. The downloads, the generated pieces and the built sound are
entered with `record_external_work`

Version 10: the picture of version 6 with a voice. After the maker rejected the three candidates of version 9
and asked for a real reference, two published pieces that join Korean tradition with pop were taken as
references, with the maker's consent: measured only, nothing of them is in the film or in this repository. One
is a teaser of 24 seconds at 90 beats a minute: eleven seconds of music, a plucked riff alone for eight beats, a
hard beat for six, silence under the title, 56 % of its energy under 120 Hz. The other is a film about a city: a
singer in the manner of pansori over bass and drums, 128 beats a minute, one level throughout. The listening
model was given both, the sound of version 6 and one piece of the stopped round, with the same question as
before. Of eight pieces in all it named Korea for one: the one with the Korean voice. The teaser, a real Korean
zither on a first-rate record, it took for South Asian; the sound of version 6 for Chinese, and not for a
professional record. So what tells a listener the place is the voice and its words, not the instrument or the
scale, and the new score puts a voice first (`prompts/sound-v5.json`): a woman sings old exclamations of delight
in the manner of pansori, a man answers with shouts, a modern hip-hop beat comes in late. The words were checked
in the Standard Korean Language Dictionary. Before anything went to the maker it had to pass four gates: the
listening model names Korea; it takes the piece for a professional record; `listen` hears the Korean words; the
strokes fall on the cuts. One of two generated pieces passed the first three and was laid on the film almost as
it was played, in four stretches (`edits/sound-v7.json`): the singer alone over the three slow shots; a shout,
then her chant without drums over the cuts of one a beat; the one drum stroke on the tiger; the beat from there
to the title; her last word in a long room

**Found:** The chosen piece: 94.1 beats a minute, tuned by seven cents. `listen` wrote down its words (얼씨구 절씨구
지화자 좋다, 얼쑤, 좋다); of the other piece it caught one garbled line, so that piece was dropped at no further cost.
The listening model on the chosen piece: it comes "definitively" from Korea, by the language and the manner of
singing, and sounds like a professionally produced modern record. On the sound of the finished film:
"unmistakably from Korea", and again a professional record. On the film the drum stroke falls on the cut to the
tiger (0 ms) and the strokes of the beat within -4 to +11 ms of the beats and half beats from there to the
title; a stroke on 28 of 33 beats, 29 of 32 half beats and 32 of 37 cuts. The chant before the beat is a voice
and lies up to a frame off the cuts; three of the cuts on quarter beats before the title carry no stroke. -14.2
LUFS, true peak -1.5 dBTP, loudness range 19 (a voice alone, then a full beat); the picture stream has the
checksum of version 6; QC flags only the known one-frame shot. A first reading of the two places the piece is
hung on, made with a detector written for the occasion, was about 30 ms early; the cut check showed it and the
sound was built again. Whole suite: 283 tests. Limits: we cannot hear it; the hook keeps close to one tone (D,
with turns to A, C and E), a chant more than a tune; the voice is a model's and not a singer's; whether it
pleases is for the maker to say. Waiting for the maker to hear it

## 2026-12-09 · Repository restructured as `horizon-cut`; versions 6 and 10 named finalists

**Cost:** $0

**PostLumina:** two `expression` jobs that encode the posting files of versions 6 and 10 for the release page
(H.264, CRF 21, sound copied) and at 1280 x 720 for the README (CRF 27, AAC 160k, about 9.5 MB each; kept as a
recipe); one `expression` job for the A/B clip (frames 128 to 383 of version 6, then of version 10, with a
letter drawn on each), and the 720p recipe run again on it (8.6 MB); `expression` jobs with JPEG or GIF out for
the pictures in `docs/results/`; `run_qc` for X on the two release files and on the A/B clip; `files` jobs that
copy the pictures into `docs/results/` and the release files into one folder, with a hash check, and rename
them

The maker could not choose between version 6 and version 10, and named both finalists. The repository was
restructured for publishing as `horizon-cut`: the pipeline is general and the Korea film is its worked example.
General gauges moved from `tools/gauges/` into `tools/` (`make_kscore.py` became `tools/lay_piece.py`), each
with a command line and tests; one-off builders moved to `history/builders/`; a catalog of every tool in
`tools/README.md`. New: `AGENTS.md` (instructions for an agent making a film of this kind), `docs/FINALISTS.md`
(the files each finalist is made of and the commands that build it), `docs/COSTS.md`, `docs/PITFALLS.md`,
`docs/STACK.md`, `LICENSE`. The README was rewritten for readers arriving from a post: the A/B question first,
pictures of the method, the maker's own account; the Korean and Chinese READMEs follow it. This work log was
turned from one table into one section per step. `tools/fal_client.py` no longer looks for a key outside the
repository unless a file is named

**Found:** Two bugs while the gauges were made general. `tools/sound_profile.py` placed every stroke 65 to 80
ms early (it took the time at the start of its analysis window, not at the stroke), so its count of strokes on
cuts misses strokes that land exactly on a cut. The "strokes on 33 of 37 cuts" of version 4 came from that count
and cannot be trusted; every count from version 5 on comes from `tools/beat.py`, which finds strokes its own
way. `tools/flow_sheet.py` stopped on films narrower than 480 px. Both are fixed and tested. `tools/titles.py` now
reads the font before it writes anything: a wrong font path had left a short layer in version 5. The suite
stands at 330 tests. `tools/lay_piece.py` run on `edits/piece-v7.json` gives `edits/sound-v7.json` unchanged. QC for X
on the two release files flags only what was flagged before: the gong stroke on the cut to the tiger as a click
(version 6 only) and the magpie folding its wings as a stray shot. On the A/B clip it reads two clicks, at
5.12 s (the same gong) and 12.16 s (a sung syllable that starts on a cut, as it does in version 10)

## Notes

- The test pictures and clips above were taken from the reference film. They are not in this repository.
- Our own pictures and film are measured only with `tools/frames.py` and `tools/lock_recipe.py`, which read
  without writing any picture; each such run is entered in PostLumina with `record_external_work`.
