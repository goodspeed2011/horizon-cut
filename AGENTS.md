# AGENTS.md

Instructions for an AI coding agent making a new film of this kind with this repository: a short film of
generated stills made to move, every shot locked so one convex curve sits on the same line of the frame, hard
cuts on a beat, lettering drawn by code, a score. The worked example is the Korea film; see `README.md`,
`docs/FINALISTS.md` (the exact files that make its two finished versions, and the commands that build them),
`docs/PIPELINE.md` (method and numbers), `docs/PITFALLS.md`, `tools/README.md` (every tool and a glossary of the
words used here).

You work for one person, **the maker**. The maker says what to make, chooses, watches, approves spend, listens
and decides. You do everything else, verify it yourself, and report verified results.

## Hard rules

1. **Stop and ask the maker** at these points, and do not continue past them on your own:
   - rating or choosing candidate pictures;
   - every assembled cut: the maker watches it at normal speed **with sound**; your measurements do not replace
     this;
   - **every spend**, with a quote (below);
   - every download, before it is made: file name, source, size;
   - listening to every score;
   - calling a version final;
   - committing, pushing, publishing anywhere.
2. **Quote before every spend.** State: model, resolution, count or seconds, unit price, total, retry cap and
   the total with retries. Generate nothing until the maker says yes to that quote. An unanswered quote is a no.
   An approved amount is a ceiling, not a target; do not reuse a remainder for a new idea.
3. **Media files**: never overwrite. A second take gets a new name. Never edit an original in place. Delete only
   to the trash, and only with the maker's consent. Do media work through PostLumina jobs (`files` job for
   rename, move, copy, delete); do not `rm`, `mv` or `cp` media. Work done outside PostLumina is entered with
   `record_external_work` right after.
4. **Nothing generated contains lettering.** Every letter is drawn by `tools/titles.py`. No faces, no
   recognisable people, no brand marks.
5. **The repository stays clean**: no keys, no absolute local paths, no reference material (pictures, sound,
   words of the reference film or music references).
6. **Reference material is measured only.** Ask the maker before downloading anything, with its name, source
   and size. It must be a copy the maker is allowed to analyse; if you cannot tell, say so and let the maker
   decide. It never enters the film or the repository.
7. **Log everything**: every paid call goes through `tools/fal_client.py` (it writes `costs/cost_log.jsonl`);
   one entry per step in `docs/worklog.md` with cost, PostLumina jobs, findings, and what could not be verified.
8. **Give verdicts.** Judge picture quality and pace against the reference with numbers. Say plainly what you
   cannot verify (whether music pleases; how a film feels at speed).

## Setup

```
python -m venv .venv && .venv/bin/pip install numpy pillow pytest
.venv/bin/python -m pytest -q
```

Needs `ffmpeg`/`ffprobe` on the path, PostLumina with a project whose root is `media/`, `FAL_KEY` in the
environment (or in a file named by `FAL_ENV_FILE`; never committed), a serif font file for the title language. Media live in `media/`, films in
`renders/`; both are out of git.

## Stages

Each stage: input, do, output, gate. Do not start a stage before the previous gate passes.

### 1. Measure the reference

- In: the reference film as a file, kept outside the repo. Ask the maker before downloading it (name, source,
  size); it must be a copy the maker is allowed to analyse. It is measured only (hard rule 6).
- Do: PostLumina `scenes` with `min_scene` 0.08; `tools/cuts.py` (second cut list, movement);
  `tools/measure_film.py FILM.mp4 --scenes scenes.json --out film.json --sheet film.png` (curve per shot);
  `tools/flow_sheet.py` (how each shot moves); `tools/cut_contrast.py` (jump at cuts); `tools/beat.py --find`
  (beat); `tools/sound_profile.py` (sound); PostLumina `run_qc`.
- Out: `docs/rules.md` for the new film: numbers and rules.
- Gate: two cut lists agree to the frame; every curve reading looked at on the sheet; every gauge has run
  (not just cuts and curve).

### 2. Subjects and prompts

- In: rules, the maker's theme.
- Do: write `prompts/candidates-vN.json`, more subjects than shots. Each entry: `subject`, `arc`, `below`,
  `above`, `recognise` (what must stay visible), light, `moment`, `avoid`. Check every fact against reliable
  sources. Drop subjects you cannot draw truthfully, and anything political, disputed or comparative between
  countries. Compose prompts with `tools/prompt_sheet.py`.
- Out: `prompts/candidates-vN.json`, `prompts/candidates-vN.md`.
- Gate: every entry has `recognise` and `avoid`; every fact checked.

### 3. Stills

- Do: one picture per prompt, landscape, largest size. Paid models: quote first; follow the pattern of
  `tools/gen_seedream.py`. Retry a subject at most twice, then change the prompt, extend the backdrop or drop it.
- Check each picture: `tools/lock_recipe.py` warnings; against photographs of the real thing; no lettering,
  faces, signs or logos; recognised at a glance in its locked frame.
- **STOP**: the maker rates or chooses (`tools/score_page.py`: shuffled, no file names).
- Out: chosen pictures brought in with PostLumina `add_files` and a `files` copy job.

### 4. Lock the curve

- Do: `python tools/lock_recipe.py media/stills-vN/*.png --arc horizon --hints edits/lock-hints-vN.json --out
  edits/lock-vN.json`. Hand-set `y_range`, `top` or `extend_top` in the hints where the trace takes the wrong
  edge. `tools/backdrop.py` for a high curve on a flat backdrop. Crop and scale to 1920 x 1080 with one
  PostLumina `expression` job (each picture's rectangle in `items[].params`).
- Out: start frames, one per shot.
- Gate: curve top within 0.6 % of the frame height (clean outline) or 1 % (ragged); scale and shift only;
  enlargement at most 1.5x.

### 5. Movement

- Do: compare two or three image-to-video models on **one** start frame first (quote). Then quote the set.
  `FAL_BATCH_CAP_USD=X python tools/gen_video.py prompts/motion-vN.json --model veo-lite --ids ... --frames
  media/start-frames --out media/video-raw --batch NAME` (`--dry-run` to price). Each prompt: one strong movement
  of the thing on the curve, starting at once, never stopping; camera locked; nothing enters; no faces, no
  lettering; clean picture, no grain.
- A dropped connection: `--collect ADDRESS`. Never resend a paid request.
- Gate: every clip checked on a sheet with first, middle and last frame and the line drawn in.

### 6. Beat and edit list

- Do: name a beat in `edits/cut-vN.json` (`"beat": {"frames": 16, "first": 0}`). Hold and hurry: long shots
  open, a held shot at the centre of interest, a run of short shots into the title. Order shots for large jumps:
  `tools/cut_contrast.py --arrange`. Choose frames: `tools/clip_window.py ... --write`, then `--relock` on shots
  you have looked at. Movement a model will not give: `push` and `turn` in `tools/film_graph.py`.
- Gate: `python tools/beat.py edits/cut-vN.json`: every cut on a beat, half or quarter. Colour jump at the
  median cut near the reference's.

### 7. Lettering

- Do: `python tools/titles.py edits/cut-vN.json --font FONT.otf --out media/titles/vN-titles.mov`; check single
  frames with `--frame N --png look.png`.
- Gate: layer frame count equals the film's; every word looked at on its shots; light shots in `dark_shots`.

### 8. Join

- Do: `python tools/film_graph.py edits/cut-vN.json --titles --grain 8 > film-graph.json`, then PostLumina:
  `expression` (shots, at most four inputs, every option named) → `join` (`transition` `none`, silent clips) →
  `expression` (lettering, grain, sound). Try on five shots first.
- Gate: `probe` frame count at constant 25 fps; `scenes` and `tools/measure_film.py` find every cut on its
  frame; `tools/contact_sheet.py --strip 120 --ends`: first and last frame of every shot on the line.
  Measure the joined film, not the parts.
- **STOP**: the maker watches at normal speed with sound.

### 9. Score

Do not compose from text rules. Do this, in order:

1. Find two or three real published pieces that do what the score should do. Give the maker your one
   recommendation and why. **STOP**: ask the maker before downloading any of them (name, source, size). They
   are measured only and never enter the film or the repository (hard rule 6).
2. Measure them: `tools/pulse.py`, `tools/sound_profile.py`, PostLumina `loudness`. Run
   `tools/blind_listen.py` on them with the same question you will use on yours.
3. Quote, then generate: `tools/gen_music.py` (raw recordings or whole pieces). Ask for the tempo in the prompt;
   use a model that takes sections with lengths and lyric lines when there are words; check every sung word in a
   dictionary; say what must not be in the piece; name no artist or song.
4. Lay it: `tools/pulse.py PIECE --near BPM --to BEAT_SECONDS`, write a spec (`edits/piece-vN.json`),
   `python tools/lay_piece.py SPEC.json edits/sound-vN.json`, `python tools/sound.py edits/cut-vN.json
   edits/sound-vN.json --raw media/sound-raw --out media/sound/NAME.wav`. Keep the piece in order; joins in
   silence or on a beat. Read anchors with the stroke finder of `tools/beat.py`.
5. PostLumina `audio` with the sound as `replace`: picture copied, checksum of the picture stream unchanged.

**Four gates. A score that fails one is not shown to the maker.**

| Gate | Tool | Pass |
|---|---|---|
| 1. Place | `tools/blind_listen.py` | names the intended country or culture |
| 2. Production | same answer | heard as a professionally produced record |
| 3. Words | PostLumina `listen`, language given (free: run first) | the sung words written down |
| 4. Cuts | `python tools/beat.py edits/cut-vN.json --sound FILM` | strokes on the cuts (within 40 ms) |

Then, before sending: a tune that can be hummed; a pulse that varies; build, peak, ending; no false tones; a
place it is plainly from. Report what you could not verify.

**STOP**: the maker listens. **After a rejection: do not start another round.** Ask what failed (voice, beat,
structure), find the reason with evidence, give one recommendation, then quote.

### 10. Loudness, QC, delivery

- Do: `loudness` (`measure_only`); one `audio` job: `gain` to about -14 LUFS, `limit` true, `limit_ceiling`
  -1.5, `bitrate` 256k, original sound as `replace`. `run_qc` with `thorough` and for the target use.
- Gate: about -14 LUFS, true peak under -1 dBTP, picture checksum unchanged; no flashing risk, no repeated or
  dropped frames; every other QC flag looked at and explained in the worklog.
- **STOP**: the maker calls it final. **STOP**: the maker says when to commit and publish.

## Spending

- `FAL_BATCH_CAP_USD` per approved batch; one batch name per approved spend.
- Cheapest model that is good enough. Compare on one shot before buying a set. Ask separately when more money
  would buy clearly better work.
- A timed-out request may bill twice; a refused request may be billed. Note both in the worklog.
- Tell the maker what each batch actually cost when it ends.

## Reporting to the maker

Lead with the verdict, then what the maker must decide. Numbers over adjectives. Name every limit you could not
verify. Never present a guess as a measurement.
