# How to make the film again

> **Status.** The text below describes version 3. The finished films are the two finalists, version 6 and
> version 10: the same picture with two different scores. The files each one is made of, and the commands that
> build it, are in `docs/FINALISTS.md`. The full history is in `docs/worklog.md` and the reusable pipeline in
> `docs/PIPELINE.md`.

Everything below is what we actually ran for version 3. Paths are relative to the repository. `python` means
the Python of the project's virtual environment.

The pictures, clips and sound live in `media/` and the finished files in `renders/`; both are kept out of git.
In PostLumina the project folder is `media/`. Nothing is ever overwritten: every tool here stops when its
output exists, and a second take gets a new name.

## 1. The prompts

`prompts/candidates-v4.json` is the list of subjects. Each entry says what the thing is and where it is
(`subject`), which outline makes the horizon (`arc`), what is under the arc and what is above it (`below`,
`above`), what must stay visible so that the thing is recognised (`recognise`), the light, and what the
picture must not turn into (`avoid`). The framing, the look and the no-lettering rule are added by code, in
one wording for all pictures:

```
python tools/prompt_sheet.py prompts/candidates-v4.json --out prompts/candidates-v4.md
```

`prompts/candidates-v4.md` then has one prompt per picture, ready to paste. The earlier lists are kept as they
were written (see `docs/worklog.md` for what became of them).

## 2. The pictures

One picture per prompt, landscape, as large as the model gives. Ours came from OpenAI's image model through the
image tool built into Codex, most of them 1536 x 1024. The maker looked at each picture and made it again (at
most twice more) when it showed lettering or a face, when the thing could not be recognised or was drawn wrong,
or when the arc did not cross the frame as one clean curve near half height.

Any image model can be used. For a model on fal, `tools/gen_seedream.py` shows the pattern: the same prompt,
a price check before the call, a cap per batch, a line in `costs/cost_log.jsonl`.

The chosen pictures are registered in PostLumina with `add_files` and copied into `media/stills-v4/` with a
`files` job (`op: copy`, `verify: hash`).

## 3. The lock and the start frames

```
python tools/lock_recipe.py media/stills-v4/*.png --arc horizon \
    --hints edits/lock-hints-v3.json --out edits/lock-v3.json
```

For each picture this finds the arc and writes the crop rectangle that puts the top of the arc at the centre of
a 1920 x 1080 frame, at half height. It also prints what is wrong with a picture by the rules in
`docs/rules.md`: no arc found, an arc that is too tight or too flat for a horizon, a crop that must be enlarged
by more than 1.5 times.

`edits/lock-hints-v3.json` holds what was decided by hand. In version 3 that is the range of heights to search
(`y_range`, as shares of the picture height) for four pictures in which a stronger edge was traced first: a
heap of cabbage behind the bowl, a window frame behind the fan. The other keys the tool takes are described
at the top of `tools/lock_recipe.py`.

Every crop is then cut and scaled by PostLumina, one `expression` job per picture, into `media/start-frames/`:

```
[main]crop=w=1512:h=850:x=1:y=88,scale=w=1920:h=1080:flags=lanczos,setsar=r=1[vout]
```

with the numbers of the picture's row in `edits/lock-v3.json` and `output: { container: "png" }`. PostLumina's
own `crop` tool takes video only, so stills go through an `expression` job. Its filter graphs take named
options only (`crop=w=...:h=...`, not `crop=1512:850:1:88`).

## 4. Movement

`prompts/motion-v1.json` says, per shot, what moves. The rules that hold for every clip are written once
(`common`) and added to each prompt: the camera is locked off, the framing and the arc stay where they are,
the movement starts at once, nothing new enters, no face, no lettering, a clean picture.

```
FAL_BATCH_CAP_USD=7.50 python tools/gen_video.py prompts/motion-v1.json --model veo-lite \
    --ids h01-daereungwon-dawn h02-dalhangari h03-wafer \
    --frames media/start-frames --out media/video-raw --batch D-video
```

Each call sends one start frame and gets back one clip of four seconds (96 frames at 24 a second,
1920 x 1080, no sound) at $0.20; `--seconds 6` asks for six seconds, which the last shot needs. `--dry-run`
prints the price and sends nothing. The cap is for the whole batch name, across runs.

We compared three models on one shot before choosing (`--model veo-lite`, `kling-flash`, `seedance-flash`);
`docs/worklog.md` has what was seen.

If the connection drops while a clip is being made, the request is already paid for and its result is still
there. Its address is in the error message and in `costs/requests.local.jsonl`, a file the tool keeps beside
the cost log and out of git:

```
python tools/gen_video.py prompts/motion-v1.json --model veo-lite --ids h14-hojakdo \
    --frames media/start-frames --out media/video-raw --batch D-video --collect ADDRESS
```

## 5. The edit list and the frames of each shot

`edits/cut-v3.json` is written by hand: the shots in order with their length in frames, the lettering
(`tools/titles.py` documents the format) and the loop. A shot may name its `clip`; left out, it is
`<id>-<model>.mp4`, so a second take is chosen by naming it.

```
python tools/clip_window.py edits/cut-v3.json --clips media/video-raw --model veo-lite --write
```

For every shot this takes the run of frames of its clip in which the arc stays where the clip's first frames
have it and in which the most happens, and writes the first frame of the run into the edit list (`from`).
It reads the arc on every second frame of every clip, which takes about half a minute a clip.

The video model does not always leave the arc exactly where the start frame had it, and the lock of a start
frame can sit on another edge than the one the eye follows. So the arc is read again, in the run that was
chosen:

```
python tools/clip_window.py edits/cut-v3.json --clips media/video-raw --model veo-lite --relock
```

prints, per shot, where the top of the arc is and the crop that would put it back on the line. Look at the
frames before trusting a reading: spray, sparks or a second edge can mislead it. Then name the shots whose
crop is right and write it:

```
python tools/clip_window.py edits/cut-v3.json --clips media/video-raw --model veo-lite \
    --relock h02-dalhangari h12-car-body --write
```

Where the tool reads nothing and the eye sees the arc off the line, the crop can be written into the edit list
by hand (`"crop": {"w", "h", "x", "y"}` on the shot); `relock` in `tools/clip_window.py` works it out from the
height of the top.

## 6. Lettering

```
python tools/titles.py edits/cut-v3.json --font MaruBuri-SemiBold.otf --out media/titles/v3-titles.mov
```

writes the lettering of the whole film as a movie with transparency, one frame per film frame. `--frame 330
--png look.png` draws one frame for a look. No letter in the film comes from an image or video model.

## 7. Sound

```
FAL_BATCH_CAP_USD=0.40 python tools/gen_music.py prompts/sound-v1.json \
    --ids janggu gayageum jing bed --out media/sound-raw --batch E-sound
python tools/sound.py --strokes media/sound-raw/gayageum.mp3
python tools/sound.py edits/cut-v3.json edits/sound-v1.json --raw media/sound-raw --out media/sound/v3-sound.wav
```

The first line asks for four short recordings: a gayageum plucked one note at a time, single strokes on a
janggu, single strokes on a jing, and a quiet background of flute and drone. The second lists the strokes
found in a recording, with their time, length and pitch. `edits/sound-v1.json` is the score: which stroke
goes on which cut, how loud, how much each recording is retuned so that all four are in one key, and how much
room is added. The third line builds the sound of the film from it. A recording made again will have other
strokes at other numbers, so the score has to be written again for it.

## 8. Assembly with PostLumina

```
python tools/film_graph.py edits/cut-v3.json --titles --grain 8 > film-graph.json
```

writes the filter graphs as JSON: `shots` (one graph, `filters`, and per clip its numbers, `items[].params`),
`last` (the graph of the last shot) and `finish`. The film is then put together in three steps:

| Step | Job | Settings that matter |
|---|---|---|
| The shots | one `expression` job for all shots but the last, with the graph `shots.filters`: `trim` to a run of frames, `setpts` and `fps` to play them frame for frame at 25 a second, `crop` and `scale`. Every clip is an item of the job and brings its own frame numbers and crop as `items[].params` (`trim.start_frame`, `trim.end_frame`, `crop.w` and so on). A second `expression` job makes the last shot with the graph `last.filters`, which also reads the clip of the first shot (input `tail`) and dissolves into it | `libx264`, `crf` 8, `yuv420p`, `r` 25; into `media/shots-v3/` |
| Join | `join` | the 38 shots in film order, `transition` `none`, `fps` 25, `quality` 8 |
| Finish | one `expression` job on the joined film with the graph `finish` from `film-graph.json`: the lettering layer over the film (input `titles`), then grain over everything; the sound comes from a third input through `output.map` | `libx264`, `crf` 14, `preset` `slow`, `yuv420p`, `aac` at 256k, `+faststart` |

An `expression` job takes at most four inputs, which is why the film is not one graph. A job takes a clip only
once, so two shots cannot come from the same clip. When a shot is cut again after a correction, its new file
gets a new name and takes the old one's place in the list of `join`.

Work done outside PostLumina (the lock recipe, the generation calls, the lettering layer, the sound) is
entered in it with `record_external_work`, so that the project's history is complete.

## 9. Checks

1. Frame count, frame rate and size of the finished file (PostLumina `probe`).
2. The cuts and the line: `python tools/measure_film.py renders/cut-v3.mp4 --scenes scenes.json --out film-v3.json`,
   where `scenes.json` is the answer of PostLumina's `scenes` analysis with `min_scene` 0.08. The tool also
   finds the cuts itself and says where the two lists differ; use both. For every shot it then measures where
   the top of the arc sits. A value away from the line is looked at by eye.
3. PostLumina `loudness` with `measure_only`, and `run_qc` with `thorough`: repeated or dropped frames, black
   or frozen picture, flashing risk, levels, loudness. QC reads a drum stroke placed exactly on a cut as a
   click; look at the samples before changing anything.
4. `python tools/contact_sheet.py renders/cut-v3.mp4 edits/cut-v3.json --out strips.png --columns 2 --strip 120`
   shows, for every shot, the band round the line at full size with the line marked at both ends. A top that
   the measurement missed, or a word standing in front of something as light as itself, shows here. Run it
   again with `--ends` for the first and the last frame of every shot. A video model often moves in slowly on
   its subject; the arc then creeps by a fraction of a pixel a frame, and a shot whose middle frame sits on the
   line can end several pixels off it. Four of our shots did: one was moved to a steadier run of its clip,
   three got a height correction.
5. `python tools/contact_sheet.py renders/cut-v3.mp4 edits/cut-v3.json --out docs/contact-sheet-v3.jpg` puts a
   frame of every shot on one picture, read from the film itself.
6. A person watches it at normal speed, with the sound on. The steps above do not replace this, and no tool
   here can judge whether the music is good.
7. The file for posting. The film measures -17.2 LUFS, about 3 dB under what web video usually has, with its
   highest peak at -1.0 dBFS, so a plain lift would clip. One PostLumina `audio` job on the finished film:
   `gain` 3.25, `limit` true, `limit_ceiling` -1.5, `bitrate` 256k, and the sound file of section 7 as the
   `replace` attachment, so that the sound is encoded once, from the original. The picture is copied, not
   encoded again. Measure the result (`loudness` with `measure_only`: -14.1 LUFS, true peak -1.5 dBTP,
   range 6.7 LU against 7.1 before) and run `run_qc` with the use it is for.

## Tests

```
python -m pytest -q
```
