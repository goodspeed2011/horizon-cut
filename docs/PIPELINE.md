# Pipeline

How to make a film of this kind again, and the mistakes not to repeat.

The kind of film: still pictures made by an image model, made to move by an image-to-video model, every shot
locked so that one convex arc sits at the same place in the frame, hard cuts on a beat, lettering drawn by code,
and a score. This file is written from one such film, "Korea": 39 beats of 16 frames at 25 frames a second,
624 frames, 24.96 seconds. An AI agent did the work for one person, the maker, who watched, listened, approved
every spend and decided.

The way of cutting follows Anthropic's launch film for Claude Opus 5.5. None of its pictures, sound or words are
used, and this project has no connection with Anthropic.

Other files: `docs/worklog.md` is the full history, one row per step, with every cost and every finding.
`docs/rules.md` has what was measured in the reference film and the rules taken from it. `docs/REPLICATE.md` has
the exact commands of version 3. The numbers in this file are taken from those, from the tools' own
descriptions, from `prompts/`, `edits/` and `costs/cost_log.jsonl`, and from our working notes.

1. What you need
2. The stages
3. Models
4. Tools
5. The score
6. Working with the maker
7. Checklist

## 1. What you need

| What | For what | Notes |
|---|---|---|
| Python 3.11 or later with `numpy` and `pillow` | every tool in `tools/` | `pyproject.toml`; `pytest` for the tests |
| `ffmpeg` and `ffprobe` on the path | the tools read frames and sound through them | |
| PostLumina | all handling of pictures, clips, sound and films | see below |
| An image model | the stills | any model; ours came through a subscription, at no cost per picture |
| An account with a hosted model service (fal) | clips, music, the listening model | the key in the environment variable `FAL_KEY`, or in a file named by `FAL_ENV_FILE`; never in the repository |
| A serif font file for the language of the titles | the lettering | its path is given to `tools/titles.py`; the file is not in the repository |

```
python -m venv .venv && .venv/bin/pip install numpy pillow pytest
.venv/bin/python -m pytest -q
```

The tests are in `tests/`, and `pyproject.toml` puts `tools/` on their path. The suite stood at 283 tests when
version 10 was made; `tests/test_lay_piece.py` was added after that.

Pictures, clips and sound live in `media/` and finished films in `renders/`. Both are kept out of git. In
PostLumina the project folder is `media/`.

Two rules hold everywhere. No picture, clip, sound or film is overwritten: a tool stops when its output exists
or takes the next free name, and a second take gets a new name. And every paid call is quoted to the maker
before it is made (section 6).

### PostLumina

PostLumina is a desktop product that handles media files on the local machine. The agent calls it job by job.
Here it did all media handling. Work it could not do was done by our own code and entered in its history with
`record_external_work`, so that the history of the project is complete.

| Job or analysis | What it did here |
|---|---|
| `add_files`, then a `files` job | brought pictures and clips into the project; copied with a hash check; renamed and moved earlier files; copied finished films to `renders/` |
| `probe` | frame count, frame rate, size |
| `scenes` | the cut list of a film (`min_scene` 0.08 for shots of a few frames) |
| `watch` | contact sheets and single moments of a film, for looking |
| `expression` | any ffmpeg filter graph: crop and scale stills, take a run of frames out of a clip, grade, push in, turn, lay lettering and grain over the film, tile pictures on a sheet |
| `insert`, `cut` | a still as a clip of an exact number of frames; an exact run of frames out of a clip; an excerpt as mp3 |
| `join` | the shots end to end with hard cuts (`transition` `none`) |
| `audio` | new sound on a finished film without encoding the picture again (`replace`); gain and limiter |
| `loudness` | LUFS, true peak and loudness range (`measure_only`) |
| `run_qc` | repeated and dropped frames, black or frozen picture, flashing risk, levels, loudness |
| `listen` | speech to text: the words sung in a piece, or that a piece has no speech in it |

What it could not do here, each with what we did about it:

- Its `scenes` labels for still or moving shots were not reliable where only a small area moves. Movement is
  measured by `tools/cuts.py`.
- `scenes` missed cuts between two pictures of nearly the same brightness (11 of 12 found in a rehearsal, 33 of
  35 in version 1). Our own cut finder is run beside it.
- Its `crop` tool takes video only. Stills are cropped by an `expression` job.
- An `expression` job takes at most four inputs, refuses filter options without names, takes a clip only once,
  and could not bring in a layer written to the system's temporary folder. So the film is made in steps, every
  option is named, two shots never share a clip, and layers are written inside the project.
- `join` adds an empty sound track to silent clips. Joining clips that carry sound cut from a longer file gave a
  frame rate that is not constant (38 frames in 40 frame slots). The picture is joined from silent clips and the
  sound is laid in afterwards.
- QC reads a drum stroke that falls exactly on a cut as a click, and a movement of two frames as a stray shot.
  Each flag is looked at before anything is changed.
- It has no reading of whether cuts fall on a beat (`tools/beat.py` does that), and it cannot read the beat,
  bars or key of a piece of music reliably or say what a piece sounds like (section 5).

## 2. The stages

Each stage: what goes in, what is done, what comes out, the gate that must pass before the next stage, and the
pitfalls we hit there.

### 2.1 Measure the reference film

**In.** The reference film as a file. It stays outside the repository.

**Do.**

| Question | With what |
|---|---|
| Where are the cuts | PostLumina `scenes` with `min_scene` 0.08. The default of 1 s misses shots of a few frames |
| A second opinion on the cuts | `tools/cuts.py`: the change of mean grey level from frame to frame |
| Where is the arc | `tools/arc.py`, run by `tools/measure_film.py` on the first, middle and last frame of each shot; `--sheet` writes a picture for checking by eye |
| Does a shot move at all | `tools/cuts.py`, `local_steps`: the largest change in any block of 30 x 30 pixels |
| How does it move | `tools/gauges/flow_sheet.py`: slide, turn and growth of the picture above and below the middle line |
| How far does the picture jump at a cut | `tools/cut_contrast.py`: colour and lightness of neighbouring shots |
| Does it keep a beat | `tools/beat.py`: the beat that fits its cuts best, and where the strokes of its sound fall |
| What does its sound do, in numbers | `tools/gauges/sound_profile.py`: level by time, energy by band, strokes, build |
| Flashing risk, loudness | PostLumina `run_qc` |

**Out.** A table of numbers and the rules taken from them: `docs/rules.md`.

**Gate.** Two independent cut lists agree to the frame (ours: all 37 cuts). Every arc reading has been looked at
on the sheet.

**Pitfalls.**

- We measured the cuts and the arc on the first day and built on that. How the shots move, how unlike
  neighbouring shots are and what the sound does were measured only after the maker had turned versions down.
  Run every row of the table before the first prompt is written. What the late measurements showed: the first
  shot grows by about 10 % a second, the surface under the arc slides 44 px a second in the second shot and the
  whole picture 50 px a second in the third, and 33 of the 38 shots are held; the colour jump at a cut is 32.0
  at the median, against 19.7 in our version 3; the sound rises 8.4 dB from its first third to its last, against
  6.3 in ours.
- Read the numbers for what the film does, not only for where things are. Versions 1 and 2 put the upper half
  of a round object on a flat colour, as stills. The measurements already said otherwise: the arc's radius is
  0.9 to 3.6 frame widths, so it crosses the frame like a horizon and is never a whole small circle, and all
  three opening shots move. Version 2 was turned down and the work started again.
- The arc was found automatically in 32 of the 37 shots that have one. Five needed a hint, the range of heights
  to search, because a stronger edge elsewhere was picked first. On ragged or soft outlines the top is known to
  about 1 % of the frame height, on clean ones to about 0.1 %.
- The reference has no steady beat: read with `tools/beat.py`, 35 % of the strokes of its sound fall on a beat
  or half beat, against 26 % for strokes that fall anywhere. Cutting to a beat (stage 2.7) is our own choice,
  not a rule taken from it.

### 2.2 Choose the subjects and write the prompts

**In.** The rules, and a theme.

**Do.** Write the subjects as a list (`prompts/candidates-v4.json`). An entry says what the thing is and where it
is (`subject`), which outline makes the arc (`arc`), what is under the arc and above it (`below`, `above`), what
must stay visible so that the thing is recognised (`recognise`), the light, what happens in the frame
(`moment`), and what the picture must not turn into (`avoid`). The framing, the look and the no-lettering rule
are added by `tools/prompt_sheet.py`, in one wording for every picture. Look up the facts of each subject before
it goes on the list. Write more subjects than the film has shots: list v4 has 44 subjects for 38 shots.

**Out.** `prompts/candidates-vN.json` and the prompts made from it, `prompts/candidates-vN.md`.

**Gate.** Every entry names what must stay recognisable and what to avoid. Every fact has been checked. Subjects
whose outline or look could not be confirmed are out.

**Pitfalls.**

- List v1 asked for the arc so close that only an edge of the thing was left. A royal tomb became a plain green
  hill; a diver's float could not be told from a buoy. Nothing from list v1 is in the film. What tells the viewer
  what a thing is stands on the arc and behind it; the prompt has to name it.
- List v3 put round objects on flat colours. The pictures were chosen and locked one by one, and the film made
  of them was a row of objects without life. A picture has to be a scene, with a place and light.
- Subjects left out because they could not be drawn truthfully: a silk lantern (two encyclopedias disagree on
  which colour is on top), the light trail of a night launch (in photographs a straight line, not an arc), a
  curved screen (not recognisable without a brand).
- Pick subjects that have the arc by nature. Do not ask the image model to bend anything.

### 2.3 Generate the stills

**In.** The prompts.

**Do.** One picture per prompt, landscape, as large as the model gives. Ours came from OpenAI's image model
through the image tool built into Codex, most of them 1536 x 1024, under a subscription. For a model on fal,
`tools/gen_seedream.py` shows the pattern: the same prompt, a price check before the call, a cap per batch, a
line in the cost log. To compare models, `tools/score_page.py` shows the pictures one at a time, shuffled and
without file names.

**Out.** Pictures in a folder under `media/`.

**Gate.** Stage 2.4.

**Pitfalls.**

- Asking again with the same prompt did not move the arc. In six subjects the top of the arc stayed in the
  upper third of the picture in all three tries. Set a limit (ours: at most two more tries), then change the
  prompt, extend the backdrop (stage 2.5) or drop the subject.
- No picture is asked for with writing in it. Every letter of the film is drawn by code.

### 2.4 Check the stills

**In.** The pictures.

**Do.**

1. `tools/lock_recipe.py` prints what is wrong with each picture by the rules: no arc found, an arc too tight or
   too flat for a horizon, a crop that must be enlarged more than 1.5 times.
2. Compare each picture with what the real thing looks like. In our first batch of twelve, three were drawn
   wrong: a diver's float with a curved tube drawn over it, an iron cauldron with a stepped lid, a jar in front
   of a white shape that is nothing in particular.
3. Look for lettering, faces and anything that could pass for a sign or a logo.
4. Look at each picture as the frame the film will show, after the lock, on a sheet. A subject stays only if it
   is recognised at a glance in that frame.
5. The maker scores or chooses.

The chosen pictures are entered in PostLumina with `add_files` and copied in with a `files` job (copy with a
hash check).

**Out.** One chosen picture per shot.

**Gate.** Every picture passes all four checks in its locked frame, and the maker has seen them.

**Pitfalls.**

- A picture that is good whole can fail in its frame. Before the backdrop was extended, a mask showed only its
  forehead and a stone figure only its hat. A ship propeller filled the frame with one blade and read as a brass
  dome.
- Small things matter at full size: a pale strip on a pillar could pass for a signboard, and another try of
  that picture was used.

### 2.5 Lock the arc and crop

**In.** The chosen stills.

**Do.**

```
python tools/lock_recipe.py media/stills-v4/*.png --arc horizon \
    --hints edits/lock-hints-v3.json --out edits/lock-v3.json
```

For each picture this finds the arc and writes the crop that puts its top at the centre of a 1920 x 1080 frame,
at half height. Only scale and shift are used; the picture is never rotated, stretched or warped. What is decided
by hand goes into the hints file: the range of heights to search (`y_range`), a lock point (`top`), a backdrop
that may be continued upward (`extend_top`). PostLumina then cuts and scales each crop with an `expression` job
(`crop`, `scale`, PNG out). One job can crop every picture differently: each brings its rectangle in
`items[].params`.

**Out.** The lock recipe (`edits/lock-vN.json`) and one start frame of 1920 x 1080 per shot.

**Gate.** The top of the arc is on the line within 0.6 % of the frame height (6 pixels) for a clean outline and
1 % for a ragged one. In a test of three stills the tops landed at 540.2, 540.5 and 539.5 pixels for a target of
540.0.

**Pitfalls.**

- Lock the top of the traced outline, not the top of the fitted circle. On an outline that is not a circle (a
  leaf) the first version of the lock was 9 pixels off.
- A stronger edge is traced first: a heap of cabbage behind a bowl, a window frame behind a fan. Four of 38
  pictures needed the range of heights set by hand.
- A flat rim has no single highest point: on a jar the automatic lock was 4 % of the width off centre. A band
  that glows has two edges: a ring of fire sat 3 % of the frame height above the line because the trace took
  the inner one. Both are fixed by a lock point set by hand.
- A reading can be off where the eye is not. Three shots measured 1.6 to 2.5 % off while their outer outline
  was on the line: the trace had picked a pattern, the inside of a rim, a shoulder. Look before correcting.
- A high arc means a large enlargement. Where the subject stands on one flat backdrop, `tools/backdrop.py`
  adds rows above the picture so that the crop stays under 1.5 times. Its first version repeated the top row and
  left streaks. It cannot continue a backdrop that is not flat, such as a snowy yard.

### 2.6 Make the stills move

**In.** The start frames, and a list of what moves in each shot (`prompts/motion-v1.json`, `motion-v2.json`).
The rules for every clip are written once (`common`) and added to each prompt: the camera is locked off, the
framing and the arc stay where they are, the movement starts at once, nothing new enters, no face, no lettering,
a clean picture.

**Do.** Compare models on one start frame before buying the whole set (section 3). Then:

```
FAL_BATCH_CAP_USD=7.50 python tools/gen_video.py prompts/motion-v1.json --model veo-lite \
    --ids h01-daereungwon-dawn h02-dalhangari h03-wafer \
    --frames media/start-frames --out media/video-raw --batch D-video
```

`--dry-run` prints the price and sends nothing. Each call sends one start frame and gets back one clip. With the
model we chose a clip is four seconds, 96 frames at 24 a second, 1920 x 1080, without sound, for $0.20.

**Out.** One clip per shot in `media/video-raw/`, entered in PostLumina.

**Gate.** Every clip is looked at on a sheet with its first, middle and last frame and the line drawn in: the
arc holds, the thing stays recognisable, something plainly moves, nothing was added.

**Pitfalls.**

- Small movements read as stills. The first list asked for a drift of mist, a tremble of grass, a glow, and
  several shots changed by less than 3 grey levels from frame to frame. The second list asks for one strong
  movement of the thing on the arc that never stops. 8 of its 9 clips are in the film.
- The model moves in slowly on its subject even when told not to. The arc then creeps by a fraction of a pixel a
  frame, and a shot whose middle frame is on the line can end several pixels off it. Check the first and the
  last frame of every shot (`tools/contact_sheet.py --strip 120 --ends`). Four shots of version 3 crept: one was
  moved to a steadier run of its clip, three got a height correction.
- Some subjects the model will not hold still. The first take of the wafer rose 156 px; a retake whose prompt
  holds the wafer and moves only the light rose about 31 px. A jar asked to turn lost its glaze in white flakes
  and its arc drifted 44 px; that clip was turned down.
- Do not ask for film grain in a clip. One take came back with scratches, dust and stars fading in and out. Ask
  for a clean picture and put grain over the whole film once, at the end.
- Giving a model the start frame as the last frame too holds the arc within half a pixel and stops everything
  else: the clip is a still.
- If the connection drops while a clip is being made, the request is already paid for and its result is still
  there. `--collect ADDRESS` fetches it by the address of the request. Do not send the request again.
- Movement a model does not give can be made in code. `tools/film_graph.py` writes a slow push-in (`push`) and a
  turn of what lies under the arc about the centre of the arc's circle (`turn`), so the outline stays and the
  surface slides. Only a clean round outline that nothing crosses can be turned.

### 2.7 Choose a beat and build the edit list

**In.** The clips, and the measurements of stage 2.1.

**Do.**

1. Name the beat in the edit list: `"beat": {"frames": 16, "first": 0}` is one beat every 16 frames, 93.75 a
   minute at 25 frames a second. Every shot is a whole number of quarter beats long.
2. Hold and hurry. Ours: the opening for 4, 2 and 2 beats, six shots of a beat, four of half a beat, one shot
   held for 2 beats with a push toward its centre of interest, more shots of a beat with one held for 2, then
   eight of half a beat and eight of a quarter into the title.
3. Choose the order for large jumps at the cuts: `tools/cut_contrast.py --arrange` swaps shots between places of
   the same length, so no cut moves. Shots may carry a `kind`, and two neighbours of one kind cost points.
4. Choose the frames of each shot: `tools/clip_window.py --write` takes, from every clip, the run in which the
   arc stays where it is and the most happens. `--relock` reads the arc again inside that run and prints the
   crop that would put it back on the line. A pass over all clips took about 22 minutes.

**Out.** The edit list, `edits/cut-vN.json`: the shots in order with clip, first frame, length, and where
needed `crop`, `grade`, `push`, `turn`; the lettering; the loop.

**Gate.** `python tools/beat.py edits/cut-vN.json` puts every cut on a beat, a half beat or a quarter (ours: 25,
8 and 4 of 37). The colour jump at a cut is near the reference's (ours 34.6 at the median, reference 32.0).

**Pitfalls.**

- Version 3 took the shot lengths of the reference frame for frame. Version 4 then put a drum stroke on almost
  every cut and still had no pulse: strokes that come as unevenly as the cuts do not make one. The best beat for
  those cuts put 43 % of them on a beat or half beat, against 24 % for cuts that fall anywhere.
- One pace from start to end tires the eye. Version 4 had 3 shots of 16 frames or more before the end card and
  the maker found every shot went by too fast. Version 5 has 17.
- Neighbouring shots that are alike cut softly however fast they are cut: version 3 measured 19.7 at the median
  cut against the reference's 32.0. A new order of the same shots and a grade per shot brought it to 33.4
  without any new picture.
- The arc reading is misled where something bright crosses the arc: a stream of milk, splashes of rain, a dyke
  behind a heap of salt. A crop is written only for a shot that was looked at.
- A correction belongs to a take. When a shot got a new clip it kept the crop of its earlier take and its arc
  sat 17 px low. It was found by measuring the joined film.

### 2.8 Titles

**In.** The edit list with its `lettering`, and a font file.

**Do.**

```
python tools/titles.py edits/cut-vN.json --font FONT.otf --out media/titles/vN-titles.mov
python tools/titles.py edits/cut-vN.json --font FONT.otf --frame 330 --png look.png
```

The first line writes the lettering of the whole film as a movie with transparency, one frame per film frame.
The second draws one frame for a look. A word appears on a cut and stands just above the line while the pictures
change under it. The layer is laid over the joined film before the grain, so the grain runs through the letters.

**Out.** One transparent layer as long as the film.

**Gate.** The layer has the frame count of the film. Every shot under a word has been looked at with the word on
it.

**Pitfalls.**

- A word needs a quiet place to stand. In one shot an arrow ran through the word, and a white word was weak in
  front of a paper window. Two shots changed places and the halo under the lettering went from 0.22 to 0.5.
  Shots whose picture is light are listed in `dark_shots` and get dark lettering.
- Size for a phone. The opening words went from 5.5 % of the frame height to 7 %.
- A run of the lettering stopped at frame 288, on a wrong font path, and left a file that is not used. Count
  the frames of the layer before it is laid over the film.

### 2.9 Join

**In.** The clips, the edit list, the lettering layer, the sound.

**Do.** `python tools/film_graph.py edits/cut-vN.json --titles --grain 8 > film-graph.json` writes the filter
graphs. PostLumina then makes the film in three steps:

| Step | Job | What it does |
|---|---|---|
| The shots | one `expression` job for all plain shots; one each for a pushed or turned shot and for the last shot | takes a run of frames out of each clip and plays it frame for frame at 25 a second (the clips are made at 24, so nothing is blended or dropped), with the clip's own frame numbers, crop and grade in `items[].params`; the last shot dissolves into the frames before the first, so the film loops |
| Join | `join` | the shots in film order, `transition` `none` |
| Finish | one `expression` job | the lettering layer over the film, grain over everything, the sound from a third input |

**Out.** The film, and a line in the worklog with the jobs that ran.

**Gate.** `probe`: the frame count of the edit list at a constant 25 frames a second. `scenes` with `min_scene`
0.08 and `tools/measure_film.py` find every cut on the frame of the edit list, and every arc is on the line.
`tools/contact_sheet.py` with `--strip` shows the band round the line of every shot at full size.

**Pitfalls.**

- Try the steps on five shots before the whole film.
- Measure the joined film, not the parts. Both mistakes of version 5 were found there.
- When a shot is cut again, its file gets a new name and takes the old one's place in the list of `join`.
- The limits of the `expression` job and of `join` are listed in section 1.

### 2.10 Sound

The score is a list of layers (`edits/sound-vN.json`). `tools/sound.py` builds the sound from it, and PostLumina
puts the sound on the finished picture. A new score does not need a new picture: film versions 7 to 10 all carry
the picture of version 6, with the same checksum of the picture stream. How a score is made, and how several
of them failed, is section 5.

### 2.11 Loudness and the file for posting

**In.** The finished film and the sound file it was made with.

**Do.** Measure with PostLumina `loudness` (`measure_only`). Then one `audio` job on the film: `gain` by what is
missing to the target, `limit` true, `limit_ceiling` -1.5, `bitrate` 256k, and the original sound file as the
`replace` attachment, so that the sound is encoded once and the picture is copied. Measure the result and run
`run_qc` for the use the file is for.

**Out.** A second file beside the film, same picture, louder sound.

**Gate.** About -14 LUFS, true peak at or under the ceiling, and the checksum of the picture stream unchanged.

**Pitfalls.**

- A plain lift clips. Version 3 measured -17.2 LUFS with its highest peak at -1.0 dBFS; 3.25 dB of gain with
  the limiter gave -14.1 LUFS and a true peak of -1.5 dBTP.
- The gain is different for every score (3.1 to 7 dB over our versions). Measure first.
- Know what the limiter touches. In version 3 seven strokes rose above the level where it starts, 0.06 % of the
  running time.

### 2.12 QC and watching

**Do.** PostLumina `run_qc` with `thorough` on every assembly. Before trusting it we gave it two test clips with
repeated frames; it reported both and nothing on the untouched clip.

**Gate.** No flashing risk, no repeated or dropped frames, no black or frozen picture, format and loudness right
for the use. Every other flag has been looked at and explained in the worklog. Then the maker watches the film
at normal speed with the sound on. The measurements do not replace that.

**Pitfalls.**

- Two flags came back version after version and were explained each time: a click, which is a drum or gong
  stroke on a cut (looked at sample by sample, the stroke rises over several milliseconds without a jump), and
  a stray shot, which is a bird in a painting folding its wings in two frames.
- Brightness may jump freely across a cut as long as QC reports no flashing risk. The reference jumps by 49 of
  255 levels at the median cut.

### 2.13 Records and costs

- `costs/cost_log.jsonl`: one line per paid call, written by `tools/fal_client.py` as soon as the service has
  accepted the request. The addresses of the requests go into `costs/requests.local.jsonl`, which stays out of
  git.
- `docs/worklog.md`: one row per step. What changed, what it cost, which PostLumina jobs ran, what was found,
  and what could not be verified.
- PostLumina's own history, with `record_external_work` for everything done outside it: the lock recipe, the
  generation calls, the lettering layer, the built sound, downloads.
- Prompts, edit lists, lock recipes and scores are kept for every version, also the ones that were thrown away.
  Most carry a `note` that says why they were written.

## 3. Models

Every model that was tried. Prices are what the cost log holds: the amount counted for each call before it was
sent.

| Model | Endpoint | Tried for | Price as logged | Calls, total | Verdict |
|---|---|---|---|---|---|
| OpenAI's image model, through the image tool built into Codex | not on fal | every still in the film (lists v3 and v4) | subscription; not in the cost log | - | Kept. The tool does not say which model version it runs |
| Seedream 5.5 | `bytedance/seedream/v5.5/text-to-image` | 12 comparison pictures from list v1, 3840 x 2160 | $0.03 a picture | 12, $0.36 | Not in the film. No lettering and no people in any picture; three of twelve drawn wrong. The whole of list v1 was thrown away for its framing |
| Veo 3.1 Lite | `fal-ai/veo3.1/lite/image-to-video` | every clip in the film | $0.05 a second at 1920 x 1080 without sound: $0.20 for 4 s, $0.30 for 6 s | 49, $10.00 | Kept. It held the framing and the arc, was the only one of the first three run at 1920 x 1080 and cost least |
| Kling 4.0 Flash | `kling/v4/flash/image-to-video` | one clip of 3 s, same start frame | $0.094 a second | 1, $0.28 | Not chosen: gives 1280 x 720 |
| Seedance 2.5 Flash | `bytedance/seedance-2.5/flash/image-to-video` | one clip of 4 s at 1280 x 720, same start frame | $0.014 per thousand tokens; this clip is 86.4 thousand | 1, $1.21 | Not chosen: six times the price of the clip that was kept, at a smaller size |
| HappyWan | `alibaba/happy-wan/image-to-video` | two clips of 2 s at 1280 x 720 on the wafer shot | $0.025 a second at 480p; a second at 720p is billed as two | 2, $0.20 | Not adopted. From the start frame alone the wafer rose 33 px in two seconds. With the start frame given as the last frame too, the top stayed within 0.4 px and nothing moved. Softer than the clip in use when enlarged |
| Seedance 2.5 | `bytedance/seedance-2.5/us/image-to-video` | one clip of 4 s at 1280 x 720 on the wafer shot | $0.0214 per thousand tokens, counted as $0.473 a second | 1, $1.89 | Not adopted. The steadiest of all (the top sank 6 px in four seconds), but a white glare crossed the wafer and its colours faded, and it was the softest: 3 Mbit/s as delivered |
| Lyria 3 | `fal-ai/lyria3` | six raw recordings of single instruments and a background; two whole pieces | $0.04 a call, about half a minute of sound | 9, $0.36 | Kept for raw recordings: the score of version 6 is cut from them. One request was refused by the content check and is counted. Its two whole pieces were not laid on the film |
| Lyria 3.5 | `google/lyria-3.5` | five whole pieces from a prompt | $0.10 a piece | 5, $0.50 | Two became candidates a and b of version 9, rejected by ear. Two belong to a round that was stopped. Of the one with a voice, speech-to-text caught one garbled line |
| ElevenLabs Music v2.5 | `elevenlabs/music/v2.5` | two whole pieces from a plan of sections with lengths | $0.60 a minute: $0.28 for 27.92 s, $0.32 for 32 s | 2, $0.60 | The first was candidate c of version 9, rejected with the others. The second, with lyric lines in the plan, is the score of version 10, waiting for the maker's verdict |
| A listening model | `fal-ai/audio-understanding` | nine blind listenings | $0.01 per 5 seconds of sound | 9, $0.47 | Kept as a gate for scores, with the limits given in section 5 |

Spent, by batch:

| Batch | What | Calls | Cost |
|---|---|---|---|
| `A-seedream-v1` | 12 comparison pictures | 12 | $0.36 |
| `C-video-compare` | three video models on one start frame | 3 | $1.69 |
| `E-sound` | four raw recordings | 4 | $0.16 |
| `D-video` | 37 clips of the first motion list | 37 | $7.50 |
| `D-video-retry` | two retakes | 2 | $0.50 |
| `D-happy-wan-test` | a fourth video model, two clips of one shot | 2 | $0.20 |
| `E-seedance-test` | a fifth video model, one clip of one shot | 1 | $1.89 |
| `G-sound-2` | two more raw recordings, one request refused and counted | 3 | $0.12 |
| `F-motion-2` | seven clips of the second motion list | 7 | $1.40 |
| `I-motion-3` | two more clips of the second motion list | 2 | $0.40 |
| `K-score` | five whole pieces, and two of a round that was stopped | 7 | $0.76 |
| `L-listen` | five blind listenings | 5 | $0.26 |
| `M-listen-ref` | blind listenings of the two references | 2 | $0.09 |
| `N-voice` | two pieces with a voice, two blind listenings | 4 | $0.54 |
| | **All** | **91** | **$15.87** |

By kind: clips $13.58, music $1.46, listening $0.47, pictures $0.36. Of the clips, $10.00 went to the model of
the film and $3.58 to the four other video models, each tried on one shot.

The cost log holds what our own code counted. One request for a piece timed out before the service returned a
job number and was sent again; the log has one charge for it, and the bill of the service may show two.

## 4. Tools

Every file in `tools/`, by stage. The first lines of each file say more.

Measuring:

| File | What it does |
|---|---|
| `frames.py` | Reads frames out of a video file with ffmpeg, without writing anything |
| `arc.py` | Finds the arc in a frame: its highest point and its radius |
| `cuts.py` | Frame-to-frame change: where the cuts are, and how much each shot moves |
| `measure_film.py` | Measures a film shot by shot: length, movement, where the arc sits, the jump at every cut |
| `cut_contrast.py` | How far the picture jumps at every cut, and an order of the shots that makes the jumps larger |
| `beat.py` | Where the cuts of an edit list fall on the beat, which beat fits a list of cuts best, and whether the sound strikes on beats and cuts |
| `pulse.py` | Where the beats of a piece of music fall: its tempo, its first beat, its bars, and what each beat holds |
| `contact_sheet.py` | One picture with a frame of every shot of a finished film; with `--strip`, the band round the line at full size |

Prompts and stills:

| File | What it does |
|---|---|
| `prompt_sheet.py` | Turns the list of subjects into image prompts with one wording for the framing and the rules |
| `gen_seedream.py` | Makes candidate pictures with Seedream 5.5, one per subject, through the cost guard |
| `score_page.py` | A local page for scoring candidate pictures one at a time, shuffled and without file names |
| `score_page.html` | The page that `score_page.py` serves |

Lock:

| File | What it does |
|---|---|
| `lock.py` | The crop that puts the top of a picture's arc on the line, by scale and shift only |
| `lock_recipe.py` | Works out the lock crop for a set of stills, writes it as a recipe and says what is wrong with each picture |
| `backdrop.py` | Continues the flat backdrop of a picture upward, so that a high arc needs less enlargement |

Movement and edit:

| File | What it does |
|---|---|
| `gen_video.py` | Turns locked start frames into clips with an image-to-video model, through the cost guard |
| `clip_window.py` | Chooses, for every shot, the run of frames of its clip that goes into the film, and reads the arc again there |
| `film_graph.py` | Writes the filter graphs that turn the clips into the film, for PostLumina `expression` jobs: runs of frames, crop, grade, push, turn, loop, lettering, grain |

Lettering:

| File | What it does |
|---|---|
| `titles.py` | Draws the lettering of the film as its own transparent layer, one frame per film frame |
| `render_cut.py` | Renders a cut file of stills to a film or to single frames. Used for versions 1 and 2 |
| `wordmark.py` | The geometry of the closing wordmark of versions 1 and 2, drawn with plain strokes |

Sound:

| File | What it does |
|---|---|
| `gen_music.py` | Makes raw recordings or whole pieces with a music model, one file per entry of a sound list, through the cost guard |
| `sound.py` | Builds the sound of the film from a score: single strokes and notes on cuts and beats, stretches of a recording, bent notes, a drum machine and bass made in code, a room |

Money:

| File | What it does |
|---|---|
| `fal_client.py` | The cost guard: prices every call before it runs, holds it to a cap per batch, writes it to the cost log, and can collect a result that was paid for and lost |
| `fal_schema.py` | Prints the input fields of a model on fal from its public schema. No key needed |

`tools/gauges/` holds helper scripts written for one question or one file; `tools/gauges/README.md` lists them.
Those named in this file: `flow_sheet.py` and `sound_profile.py` (stage 2.1), `make_kscore.py`, `blind_listen.py`
and `hear.py` (section 5).

## 5. The score

Most rounds were lost here. The picture has stood since version 6. Four more versions changed only the score:
three were rejected by ear and the fourth is waiting.

| Film version | Score | What it is | What became of it |
|---|---|---|---|
| 3 | `edits/sound-v1.json` | single recorded strokes laid on the cuts: a plucked note on every cut, a drum where each word enters, a gong on the title, over a quiet background | measured, not heard; the film was found not gripping |
| 4 | `edits/sound-v2.json` | a low drum stroke on every cut, light strokes between the cuts, a held low tone, a rush of noise into the title | no pulse; the maker found it did not sound Korean |
| 5 and 6 | `edits/sound-v3.json` | a beat made in code under a zither riff put together from single recorded notes, with drums and gongs | accepted by the maker; it stands |
| 7 | `edits/sound-v4.json` | the same, with a drum cycle in three, a three-tone mode and bent notes, written from what is known of the music | rejected by ear: it thuds and is not pleasant |
| 8 | `edits/sound-v5.json` | score 3 with the zither playing the refrain of a folk song, taken from a written score | rejected: no better than version 6 |
| 9 a, b, c | `edits/sound-v6-a.json`, `-b`, `-c` | whole pieces played by music models from our own descriptions, laid on the film's beat | all three rejected; the maker asked for a real reference |
| 10 | `edits/sound-v7.json` | a piece with a singer, after two published references were measured | waiting for the maker |

### 5.1 Do not compose from text

The scores of film versions 7, 8 and 9 were each built from written descriptions: what the books say about a
rhythm and a mode, a tune in notation, our own wording of what a style sounds like. Each was correct by its
description. Each was rejected the first time a person heard it. An agent that cannot hear has no way to catch
this before the maker does.

The rule that came out of it:

1. Find a real published piece that does what the score should do. Give the maker two or three to hear and say
   which one you would follow and why.
2. Get the maker's consent before downloading anything: file, source, size. Keep the files outside the
   repository. Nothing of a reference goes into the film.
3. Measure the reference: tempo and bars (`tools/pulse.py`), sections, level by time and spectrum
   (`tools/gauges/sound_profile.py`), loudness (PostLumina `loudness`).
4. Only then make anything.

Our two references were a 24-second teaser and a film about a city. Measured: the teaser has eleven seconds of
music at 90 beats a minute, a plucked riff alone for eight beats, a hard beat for six, silence under the title,
and 56 % of its energy under 120 Hz. The film about a city has a singer in the manner of pansori over bass and
drums, at 128 beats a minute and one level throughout.

### 5.2 After a rejection, stop

After the three candidates of version 9 were rejected, we started a second round of variants on our own. The
maker stopped it after two of three pieces: it was another guess. After a rejection, do not start the next
round. Find out why with evidence, give one recommendation, then quote the cost.

A standard helps to say why. Ours, before a score goes out: a tune that can be hummed, with a rise and a place
to come home to; a pulse that is not the same stroke at the same force every time; an arc with a build, a peak
and an ending; sounds that do not ring false; and a place it is plainly from.

### 5.3 Blind listening

A listening model, `fal-ai/audio-understanding`, takes a sound file and a question and answers in words. It
costs $0.01 per 5 seconds of sound. `tools/gauges/blind_listen.py` gives each sound the same neutral question in
seven points and tells the model nothing else:

1. genre and style;
2. every instrument or sound source, in the order they come in, with what is sure and what is guessed;
3. which country or culture it sounds like it comes from, and what in the sound says so;
4. how it is built over time;
5. whether there are vocals or spoken words;
6. whether it sounds like a professionally produced modern record, and anything that sounds artificial, harsh,
   muddy, out of tune or out of time;
7. who it would appeal to.

The references and our own sounds get the same question. That is what makes the answers worth comparing.

Trust its reading of origin, genre and production quality. Do not trust its time stamps, and do not trust every
instrument name: it named an oud in a piece that had been asked to play a Korean low zither.

Write each answer to disk as it arrives. Ours first wrote its file at the end of the run, and a run that stopped
at the spending cap ended before the file was written. The script now writes after every answer.

What it said, on eight pieces of music in nine listenings:

| Piece | What is in it | Heard as coming from | Heard as a professional record |
|---|---|---|---|
| Reference: the teaser | a real Korean zither over a trap beat, on a first-rate record | South Asia | yes |
| Reference: the film about a city | a singer in the Korean narrative style, Korean words, bass and drums | Korea | no (it found the backing dated) |
| Our score of version 6 | plucked zither notes over a beat made in code | Chinese | no |
| Version 9, a and c | a dark riff of a low zither over a hip-hop beat, from two music models | the Middle East | yes |
| Version 9, b | a bright pentatonic hook of a high zither over a pop beat | East Asia, Chinese or Korean | yes |
| A piece of the stopped round | Korean percussion and shouts over a beat | Chinese | yes |
| The piece with a voice | a woman sings old Korean exclamations, a man answers with shouts, a hip-hop beat comes in late | "definitively" Korea, by the language and the manner of singing | yes |
| The finished film of version 10 | the same piece laid on the picture | "unmistakably from Korea" | yes |

Before our own piece with a voice existed, seven pieces had been heard, and the model named Korea for one: the
one with a singer in the Korean narrative style singing Korean words. A real Korean zither on a first-rate
record did not do it. Neither did a pentatonic scale, Korean percussion or shouts. So for a listener who does
not know the tradition, the place is carried by the voice and its words, not by the instrument or the scale.
That decided the direction of version 10.

### 5.4 Four gates before a score goes to the maker

1. The listening model names the right place.
2. It takes the piece for a professionally produced record.
3. Speech-to-text writes down the sung words: PostLumina `listen`, with the language given.
4. The strokes fall on the cuts: `python tools/beat.py edits/cut-vN.json --sound FILM_OR_SOUND`. It counts a
   stroke as on a cut when it is within 40 ms of it.

A candidate that fails one gate is not shown. Gate 3 is free and gate 1 is not, so run gate 3 first. Of our two
pieces with a voice, `listen` wrote down the words of one (얼씨구 절씨구 지화자 좋다, 얼쑤, 좋다) and caught one
garbled line of the other, which was dropped at no further cost.

The gates say that a score is fit to be heard. They do not say that it is good. Whether it pleases is for the
maker, and the worklog says so each time: the hook of version 10 keeps close to one tone, a chant more than a
tune, and the voice is a model's and not a singer's.

### 5.5 Lyrics

Sung words are few, old and checked. Ours are old exclamations of delight and the shouts of encouragement that a
drummer and an audience give a singer. Each was looked up in the Standard Korean Language Dictionary before it
went into a prompt: 얼씨구절씨구, 얼쑤, 지화자, 좋다. One more shout, 잘한다, is taken from an encyclopedia article
on those shouts. The meanings are written down beside the prompt (`prompts/sound-v5.json`).

### 5.6 Asking a music model for a piece

- The music models we used have no field for the tempo. Ask for it in the prompt and expect 92 to 96 for 94.
  Read the real tempo with `tools/pulse.py` and tune the piece by cents: ours were tuned by a third of a
  semitone at most, the piece of version 10 by seven cents.
- `tools/fal_schema.py` prints the fields a model does take.
- A model that takes a plan of sections, each with a length and lines of lyrics, gave words that speech-to-text
  could write down. A model that takes a prompt only gave garbled words from the same lyrics.
- Section lengths can be given in film beats: our intro and hooks were 5120 ms and 10240 ms, eight and sixteen
  beats of 640 ms. The piece still has to be read afterwards: its beat is close to the film's, not equal to it.
- Say what must not be in the piece as plainly as what must. The plan for the voice piece names what to keep
  out of every section: zithers, lutes, a fiddle, a flute, gongs, a synthesizer lead, a choir, English words.
- The wording is our own. No artist and no existing song is named in a prompt.
- A content check can refuse a prompt for its words: "boom and die away" and "cracks of the stick" were turned
  down for a drum, and a plainer wording passed. The refused request was counted.

```
FAL_BATCH_CAP_USD=... python tools/gen_music.py prompts/sound-v5.json --ids piece-voice-el \
    --out media/sound-raw --batch N-voice
```

### 5.7 Laying a played piece on a cut film

The film is cut and has a beat of 16 frames, 0.64 s. The piece was played at about that tempo. The work is to
hang chosen stretches of the piece on chosen beats of the film.

1. Read the piece: `python tools/pulse.py media/sound-raw/PIECE.mp3 --near 94 --to 0.64` prints the seconds of
   one beat, the first beat, how far the strokes lie from one line, the semitones to tune by, where the bars
   begin, where the full piece comes in, and a table of what every beat holds (low sound, high sound, level, how
   hard the low sound strikes). A piece that is not steady is laid part by part: one of ours lay up to 10 ms off
   one line from part to part.
2. Decide which stretch goes where: the quiet opening over the slow shots, the entry of the beat where the cuts
   speed up, a stop on the shot that is held, the closing accent on the title.
3. Write that as a short spec (`edits/piece-v7.json`, shortened here):

   ```
   {"source": "piece-voice-el.mp3", "period": 0.6373, "first": 0.125,
    "spans": [{"film": 0,  "piece": -0.0706, "beats": 7,    "gain": 1.6},
              {"film": 7,  "piece": 15.0232, "beats": 10.6, "gain": 1.6, "fade_out": 0.4},
              {"film": 17, "piece": 30.9912, "beats": 15,   "fade_in": 0.2},
              {"film": 32, "piece": 45.9912, "beats": 2.6,  "wet": true}],
    "extra": [{"kind": "rush", "to_frame": 512, "length": 1.2, "band": [600, 9000], "gain": 0.12}]}
   ```

   `film` is the film beat a stretch starts on, `piece` the beat of the piece it is taken from, `beats` its
   length. `gain` balances the parts against each other, `wet` puts a stretch in the room, `shift` moves a part
   whose beats lie off the line of the whole piece.
4. `python tools/gauges/make_kscore.py edits/piece-v7.json edits/sound-vN.json` writes the score: one `span`
   layer of `tools/sound.py` per stretch, tuned so that a beat of the piece is as long as a beat of the film. A
   stretch starts 8 ms before its beat, so that the stroke on the beat is whole, and overlaps the stretch
   before it by a fade of 12 ms. `tests/test_lay_piece.py` checks that the specs in `edits/` give the scores
   beside them.
5. `python tools/sound.py edits/cut-vN.json edits/sound-vN.json --raw media/sound-raw --out media/sound/NAME.wav`
   builds the sound.
6. PostLumina puts it on the film: an `audio` job with the sound file as the `replace` attachment. The picture
   is copied, not encoded again. Prove it with the checksum of the picture stream before and after.
7. `loudness` with `measure_only`; then gain and a limiter at -1.5 dBFS for a posting file near -14 LUFS (stage
   2.11). Version 10: 4 dB of gain, -14.2 LUFS, true peak -1.5 dBTP.
8. Gate 4: `tools/beat.py` on the finished film. Version 10: the drum stroke falls on the cut to the held shot
   (0 ms), the strokes of the beat within -4 to +11 ms of the beats and half beats, a stroke on 32 of 37 cuts.
   A voice does not strike like a drum: the chant before the beat lies up to a frame off the cuts.

Pitfalls:

- Read the places a piece is hung on with the same stroke finder that the cut check uses (`strokes` and `rises`
  in `tools/beat.py`). A detector written for the occasion read our two places about 30 ms early. The cut check
  showed it, and the sound was built again.
- `tools/sound.py` drops anything that would start before time 0. The stretch at film beat 0 gets no lead-in:
  it starts on its beat, and `make_kscore.py` leaves the 8 ms out there.
- Join stretches only in silence or on a beat, with a short fade. Keep the piece in its own order where
  possible. The candidates of version 9 were cut into five or six stretches each (`edits/piece-v6-a.json`,
  `-b`, `-c`), with parts left out and in one case moved; the piece of version 10 is laid almost as it was
  played, in four stretches, and both joins lie in silence.
- Balance the parts by measurement and say so. In version 10 the two stretches before the beat are 4 dB up, so
  that the voice alone, which opens the film, is 7 dB under the beat and not 11 as in the piece.
- A pricing lookup that is called too often is refused for a while. `tools/fal_client.py` keeps a price only
  for the length of one run, so many short runs in a row do this. Wait, or put the calls into one run.
- A generation request can time out before it returns a job number. Send it again, and note in the worklog
  that the service may still bill the first.

### 5.8 What PostLumina could not do for the score

- Read the beat of music reliably. Its `scenes` analysis with `beats` gave half the tempo for one reference.
  For the other it read 89.6 a minute, which is right, and marked the reading not usable; the last nine
  seconds of that film are silent. Tempo, bars and levels per beat come from `tools/pulse.py`.
- Read bars or key. `tools/pulse.py` takes the bars from where the low strokes are hardest;
  `tools/gauges/hear.py` reads the strongest tone of every half beat and the key that fits.
- Say what a piece of music sounds like. `listen` writes down speech; given music without words it reports no
  speech. That question went to the listening model.
- Lay single strokes on beats, bend a note, or lay bars of a piece on the beats of a film. That is
  `tools/sound.py`, and the built sound is entered with `record_external_work`.

What it did for the score: replaced the sound of a film without touching the picture, measured loudness, wrote
down sung words, confirmed that an instrumental piece had no speech in it, cut excerpts as mp3 for the
listening model, and ran QC.

## 6. Working with the maker

- Quote before every spend: the model, the seconds or the count, the unit price, the total, and how many
  retries the total allows. Nothing is generated until the maker has said yes to that quote.
- The cap is enforced in code, not by memory. `tools/fal_client.py` looks up the price, adds what the batch has
  already spent, and refuses the call before anything is sent if the sum would pass `FAL_BATCH_CAP_USD` (2.0 if
  not set). Give every approved spend its own batch name.
- Being allowed an amount is no reason to use it. Take the cheapest model that is good enough, compare on one
  shot before buying a set, and ask separately when more money would buy clearly better work.
- Say what cannot be verified. An agent can measure loudness, pitch, tempo and where strokes fall. It cannot
  hear whether music pleases, and it cannot watch a film at normal speed with sound. The worklog states the
  limits of each version in plain words.
- Stop where only the maker can judge: scoring or choosing pictures, watching each version at normal speed with
  the sound on, hearing the score, approving a spend, approving a download, calling a version final, committing
  and publishing.
- When the maker turns something down, do not answer with more variants (section 5.2).
- Give a verdict, not a list. When the maker cannot choose between references, say which one you would follow
  and why.
- Change one thing at a time in something the maker has accepted. Version 8 kept the accepted score and changed
  only its tune; it could be compared.

## 7. Checklist

Before anything is made

- [ ] Reference measured in full: cuts, arc, movement inside shots, jump at the cuts, beat, sound.
- [ ] Two cut lists agree to the frame. Every arc reading looked at.
- [ ] Rules written down with their numbers.

Pictures

- [ ] Every subject's facts checked; `recognise` and `avoid` written for each.
- [ ] One wording for framing and rules, added by code.
- [ ] Quote given and approved before any paid picture.
- [ ] Each picture compared with the real thing; no lettering, no face.
- [ ] Each picture judged in its locked frame, at a glance.
- [ ] Arc top on the line within 0.6 % (clean outline) or 1 % (ragged); enlargement at most 1.5 times.

Movement

- [ ] Models compared on one start frame first.
- [ ] Prompt names one strong movement, a locked camera, a clean picture, no grain.
- [ ] Each clip looked at: first, middle and last frame with the line drawn in.
- [ ] A lost request collected, not sent again.

Edit

- [ ] A beat named in the edit list; every cut on a beat, a half beat or a quarter (`tools/beat.py`).
- [ ] Shots held and hurried; neighbours unlike (`tools/cut_contrast.py`).
- [ ] Runs of frames chosen where the arc holds; first and last frame of every shot on the line.
- [ ] Lettering layer as long as the film; every word looked at on its shots.

Join and checks

- [ ] Steps tried on five shots first.
- [ ] Picture joined from silent clips; sound laid in afterwards.
- [ ] Frame count and constant frame rate; cuts on the frames of the edit list; arcs on the line, measured on
      the joined film.
- [ ] `run_qc` with `thorough`; every flag explained.

Score

- [ ] A real published reference found, heard by the maker, downloaded with consent, measured.
- [ ] Sung words checked in a dictionary.
- [ ] Tempo asked for in the prompt; real tempo read; piece tuned by cents.
- [ ] `listen` writes down the words (free) before a blind listening is paid for.
- [ ] Blind listening with the same question as the references: right place, professional record.
- [ ] Places the piece is hung on read with the stroke finder of `tools/beat.py`.
- [ ] Nothing starts before time 0; joins in silence or on a beat.
- [ ] Sound replaced without encoding the picture; checksum of the picture stream unchanged.
- [ ] Strokes on the cuts (`tools/beat.py --sound`).
- [ ] After a rejection: stop, find the reason, one recommendation, a quote.

Delivery and records

- [ ] Posting file near -14 LUFS, limiter at -1.5 dBFS, measured after.
- [ ] The maker has watched at normal speed with the sound on.
- [ ] Cost log complete; worklog row written with cost, jobs, findings and limits.
- [ ] Work done outside PostLumina entered with `record_external_work`.
- [ ] No key, no path of the machine and no reference material in the repository.
- [ ] Commit and publish only when the maker says so.
