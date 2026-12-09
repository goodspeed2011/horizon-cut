# Tools

## Words used here

This repository grew its own vocabulary. The usual words:

| Here | Usual word |
|---|---|
| arc, curve | the horizon outline that every shot shares; cutting between shots that keep it in one place is a graphic match cut |
| lock | register, align: crop a picture (scale and shift only) so that the top of its arc sits on the shared line |
| stroke | hit, onset: one struck or plucked sound, and the instant it starts |
| lettering | titles, typography |
| gauge | analyser, metric script: a tool that measures and prints numbers |
| join | concat: shots put end to end with hard cuts |
| push | push-in: a slow digital zoom toward a point |
| edit list | EDL, timeline: `edits/cut-v*.json` |
| score | the music, and also the JSON file that places its sounds on frames and beats (`edits/sound-v*.json`); not sheet music |
| piece | a whole track played by a music model, as opposed to single recorded strokes |
| posting file | delivery file: the film with its sound brought to about -14 LUFS |
| the maker | the person the agent works for, who chooses, approves spend and decides |

Which of the files in `edits/` and `prompts/` make the two finished films: `docs/FINALISTS.md`.

## Catalog

Every file in `tools/`, grouped by the stage of the pipeline it serves (`docs/PIPELINE.md` section 2).
Commands are run from the repository root with the project's Python. The first lines of each file, and
`--help`, say more. A tool stops rather than write over an existing file; the exceptions are noted
(`clip_window.py --write` updates the edit list it is given).

Requirements: Python 3.11+, numpy, Pillow, and `ffmpeg` / `ffprobe` on the path. The paid tools need a fal key:
`fal_client.py` looks in the environment variable `FAL_KEY`, then in the file named by `FAL_ENV_FILE`, then in
`.env` in the repository root (git ignores it). Library modules (no command) are imported by the others; `pyproject.toml`
puts `tools/` on the import path for the tests, and the commands find each other because they sit in one folder.

Cost: **free** runs on this machine only. **paid** calls a model on fal through `fal_client.py`, which prices
the call first, stops at `FAL_BATCH_CAP_USD` per batch (default 2) and logs it to `costs/cost_log.jsonl`.

## Measure the reference

| Tool | Problem it solves | Command | Reads | Writes | Cost |
|---|---|---|---|---|---|
| `frames.py` | Read frames of a video without temp files | library | video | nothing | free |
| `arc.py` | Find the arc in a frame: top point and radius | library | frame array | nothing | free |
| `cuts.py` | Frame-to-frame change: cuts, and whether a shot moves (`local_steps`) | library | frames | nothing | free |
| `measure_film.py` | Shot by shot: length, movement, where the arc sits, jump at every cut, the shared line | `.venv/bin/python tools/measure_film.py FILM.mp4 --scenes scenes.json --out film.json --sheet film.png` | film; optional PostLumina `scenes` answer, `--hints` JSON | measurements JSON, check sheet PNG | free |
| `flow_sheet.py` | How each shot moves: slide, turn, push in, above and below the middle line | `.venv/bin/python tools/flow_sheet.py FILM.mp4 SHOTS.json flow/ref [--gap 6]` | film; shots as `[start, end)` pairs or an edit list | `ref.json`, `ref-N.jpg` sheets with patch moves drawn | free |
| `sound_profile.py` | A soundtrack in numbers: level over time, bands, strokes, pulse, build, strokes on cuts | `.venv/bin/python tools/sound_profile.py FILM.mp4 [CUTS.json] ...` | video or sound; optional cut list after each file | prints only | free |

`cut_contrast.py` and `beat.py` (below) are also run on the reference.

## Prompts

| Tool | Problem it solves | Command | Reads | Writes | Cost |
|---|---|---|---|---|---|
| `prompt_sheet.py` | One wording for framing and rules across all image prompts | `.venv/bin/python tools/prompt_sheet.py prompts/candidates-v4.json --out prompts/candidates-v4.md` | candidates list (`subject`, `arc`, `below`, `above`, `recognise`, `avoid`, ...) | prompt sheet (Markdown) | free |

## Generate (paid)

| Tool | Problem it solves | Command | Reads | Writes | Cost |
|---|---|---|---|---|---|
| `fal_client.py` | Price, cap and log every model call; collect a paid result whose wait was lost | library | the key: `FAL_KEY`, else the file named by `FAL_ENV_FILE`, else `.env` in the repository root | `costs/cost_log.jsonl`, `costs/requests.local.jsonl` (not in git) | — |
| `fal_schema.py` | Print the input fields of a fal model | `.venv/bin/python tools/fal_schema.py MODEL_ID [...]` | public schema over the network | prints only | free, needs network |
| `gen_seedream.py` | Candidate stills, one per subject, same prompt as the sheet | `FAL_BATCH_CAP_USD=0.54 .venv/bin/python tools/gen_seedream.py prompts/candidates-v1.json --ids ID ... --out media/candidates --batch NAME` | candidates list | one picture per id | **paid** |
| `gen_video.py` | Locked start frame to a short clip; `--dry-run` prices only, `--collect` fetches a lost result | `FAL_BATCH_CAP_USD=1.72 .venv/bin/python tools/gen_video.py prompts/motion-v1.json --ids ID ... --model veo-lite --frames media/start-frames --out media/video-raw --batch NAME` | motion list, `<id>.png` start frames | one clip per id | **paid** |
| `gen_music.py` | Raw recordings or whole pieces from a music model | `FAL_BATCH_CAP_USD=0.40 .venv/bin/python tools/gen_music.py prompts/sound-v1.json --ids ID ... --out media/sound-raw --batch NAME` | sound list (`id`, `use`, `prompt`, optional `endpoint`, `request`, `units`) | one sound file per id | **paid** |

## Check stills

| Tool | Problem it solves | Command | Reads | Writes | Cost |
|---|---|---|---|---|---|
| `score_page.py` (+ `score_page.html`) | Score candidates blind: shuffled, no file names, keyboard only | `.venv/bin/python tools/score_page.py --pictures media/candidates --list prompts/candidates-v1.json --scores scores.json` | pictures, candidates list | scores JSON, written at every key | free (local server) |

`lock_recipe.py` (next) also prints what is wrong with each picture by the rules.

## Lock and crop

| Tool | Problem it solves | Command | Reads | Writes | Cost |
|---|---|---|---|---|---|
| `lock.py` | The crop (scale and shift only) that puts the top of an arc on the line | library | arc, picture size | nothing | free |
| `lock_recipe.py` | Lock crop for a set of stills, and the problems of each picture | `.venv/bin/python tools/lock_recipe.py media/stills/*.png --arc horizon --out edits/lock-v4.json [--hints hints.json]` | pictures; optional hints JSON | lock recipe JSON (one row per picture) | free |
| `backdrop.py` | Continue a flat backdrop upward so a high arc needs less enlargement | `.venv/bin/python tools/backdrop.py edits/lock-v1.json --stills media/stills --out media/extended` | lock recipe rows with `pad_top`, stills | taller pictures | free |

The crops themselves are applied by PostLumina, one job for the set (`docs/REPLICATE.md`).

## Motion and frame choice

| Tool | Problem it solves | Command | Reads | Writes | Cost |
|---|---|---|---|---|---|
| `track_clip.py` | Does a clip keep its arc on the line? The arc's top in every frame | `.venv/bin/python tools/track_clip.py CLIP.mp4 [...] [--json track.json] [--scale 1080]` | clips | prints; optional JSON of every reading | free |
| `measure_clip.py` | Compare models or takes on one shot: how much it moves, how much fine detail it keeps | `.venv/bin/python tools/measure_clip.py START.png CLIP.mp4 [...] [--box X0 Y0 X1 Y1]` | start frame, clips | prints only | free |
| `clip_window.py` | Choose for every shot the run of clip frames that keeps the arc on the line and moves most; re-lock a drifted run | `.venv/bin/python tools/clip_window.py edits/cut-v6.json --clips media/video-raw --model veo-lite [--relock ID ...] [--write]` | edit list, clips | prints; `--write` adds `clip`, `from`, `crop` to the edit list, in place | free |

## Beat and edit list

| Tool | Problem it solves | Command | Reads | Writes | Cost |
|---|---|---|---|---|---|
| `beat.py` | Do the cuts fall on the beat, which beat fits a list of cuts, does the sound strike on it | `.venv/bin/python tools/beat.py edits/cut-v6.json [--sound renders/cut-v6.mp4] [--find]` | edit list; optional film or sound | prints only | free |
| `cut_contrast.py` | How far the picture jumps at every cut; an order of shots with larger jumps, cuts kept on the same frames | `.venv/bin/python tools/cut_contrast.py renders/cut-v3.mp4 edits/cut-v3.json [--arrange --keep 0 1 --write edits/cut-new.json]` | film (or `--colours` JSON), edit list | prints; `--write` a reordered edit list under a new name | free |

## Titles

| Tool | Problem it solves | Command | Reads | Writes | Cost |
|---|---|---|---|---|---|
| `titles.py` | All lettering drawn by code, as its own transparent layer, frame for frame | `.venv/bin/python tools/titles.py edits/cut-v6.json --font FONT.otf --out media/titles/v6-titles.mov` (`--frame N --png look.png` for one frame) | edit list (`lettering`, `line`, `fps`, `size`), font file | transparent video layer, or one PNG | free |
| `wordmark.py` | Geometry of this film's closing wordmark (versions 1 and 2); film-specific | library | — | nothing | free |

## Assemble graphs

| Tool | Problem it solves | Command | Reads | Writes | Cost |
|---|---|---|---|---|---|
| `film_graph.py` | The ffmpeg filter graphs for PostLumina `expression` jobs: runs of frames, crop, grade, push, turn, loop, lettering, grain | `.venv/bin/python tools/film_graph.py edits/cut-v6.json --titles --grain 8 > film-graph.json` | edit list | JSON of graphs and per-item params on stdout | free |
| `render_cut.py` | Render a cut of locked stills to a film or single frames (versions 1 and 2, before clips) | `.venv/bin/python tools/render_cut.py edits/cut-v1.json --lock edits/lock-v1.json --stills media/stills --out renders/cut-v1.mp4` | stills cut file, lock recipe, stills, font | mp4 or PNG frames | free |

The joining of shots with hard cuts, loudness and export are PostLumina jobs (`docs/PIPELINE.md` 2.9, 2.11).

## Sound

| Tool | Problem it solves | Command | Reads | Writes | Cost |
|---|---|---|---|---|---|
| `pulse.py` | Where the beats of a piece fall, to a few ms; semitones to tune it to the film's beat | `.venv/bin/python tools/pulse.py media/sound-raw/piece.mp3 --near 94 --to 0.64` | sound | prints only | free |
| `hear.py` | What a piece plays: strongest tone of every half beat, and its key | `.venv/bin/python tools/hear.py PIECE.mp3 PERIOD FIRST FROM_BEAT TO_BEAT` | sound; beat from `pulse.py` | prints only | free |
| `lay_piece.py` | A score that lays whole bars of a played piece on the beats of the film | `.venv/bin/python tools/lay_piece.py edits/piece-v7.json edits/sound-new.json [--film-beat 16 --fps 25]` | spec JSON (`source`, `period`, `first`, `spans`, `extra`) | score JSON for `sound.py` | free |
| `sound.py` | Build the film's sound from a score: strokes on cuts and beats, spans of a recording, a room | `.venv/bin/python tools/sound.py edits/cut-v6.json edits/sound-v7.json --raw media/sound-raw --out media/sound/v7.wav` (`--strokes FILE` lists the strokes of a recording) | edit list, score (`layers`), raw recordings | WAV | free |
| `blind_listen.py` | Ask a listening model the same neutral question about each piece, without naming it | `FAL_BATCH_CAP_USD=0.30 .venv/bin/python tools/blind_listen.py listen.json a=draft-a.mp3 b=draft-b.mp3 [--batch NAME]` | sound files | answers JSON, rewritten after each answer | **paid** ($0.01 per 5 s of sound) |

`sound_profile.py` (above) compares a built sound with the reference's.

## Checks and sheets

| Tool | Problem it solves | Command | Reads | Writes | Cost |
|---|---|---|---|---|---|
| `contact_sheet.py` | One picture of every shot of a rendered film; `--strip` shows the band round the line at full size, `--ends` first and last frames | `.venv/bin/python tools/contact_sheet.py renders/cut-v6.mp4 edits/cut-v6.json --out sheet.jpg [--columns 2 --strip 120]` | film, edit list | JPEG/PNG sheet | free |

`measure_film.py`, `beat.py --sound`, `cut_contrast.py` and `sound_profile.py` are run on each finished version
as well. Flashing, repeated frames and loudness are checked with PostLumina `run_qc`.

## Use on your own film

Film-agnostic (take any video, sound or picture, no edit list needed): `frames.py`, `arc.py`, `cuts.py`,
`lock.py`, `measure_film.py`, `flow_sheet.py`, `sound_profile.py`, `track_clip.py`, `measure_clip.py`,
`pulse.py`, `hear.py`, `lay_piece.py` (set `--film-beat` and `--fps`), `blind_listen.py`, `fal_client.py`,
`fal_schema.py`, `lock_recipe.py`, `backdrop.py`, `score_page.py`.

Read this repository's prompt lists (`prompts/`, see `docs/REPLICATE.md`): `prompt_sheet.py`, `gen_seedream.py`,
`gen_video.py`, `gen_music.py`, `score_page.py`.

Read this repository's edit-list format: `beat.py`, `cut_contrast.py`, `clip_window.py`, `film_graph.py`,
`titles.py`, `contact_sheet.py`, `sound.py`; `flow_sheet.py` and `sound_profile.py` accept it as one of their
forms. `render_cut.py` reads the older still-image cut file of versions 1 and 2. `wordmark.py` is this film's
logo and is not reusable.

The reference edit list is `edits/cut-v6.json`. Its fields:

| Field | Meaning |
|---|---|
| `fps`, `size` | frame rate and `[width, height]` of the film |
| `line`, `centre` | where every arc's top sits, as shares of the frame height and width (0.5, 0.5) |
| `beat` | `{"frames": 16, "first": 0}`: one beat every 16 frames, the first on frame 0 |
| `shots[]` | in order. `id`, `frames` (length), `clip` (file in the clips folder), `from` (first clip frame used); optional `crop` `{w, h, x, y}`, `kind` (word or list, for `cut_contrast.py`), `grade` `{lift, colour, edges}`, `push` `{per_second, from, x, y}`, `turn` `{per_second, circle}` |
| `lettering` | `font`, colours, `gap`, `words[]` and `titles[]` with `from` / `to` frames, `dark_shots` (see `titles.py`) |
| `loop` | `{"frames": n}`: the end dissolves into the n clip frames before the first shot |
| `version`, `note` | which version and why it was written |

Cut times are the running sum of `frames`; nothing else stores them. A score for `sound.py` (`edits/sound-v*.json`)
is a list of `layers` timed by frame or beat of that edit list; `sound.py`'s docstring lists the layer kinds.
