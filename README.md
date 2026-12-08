# Korea: 한국의 결

> **Status.** The text below describes version 3; the standing film is version 6. A version 10, the picture of
> version 6 with a new score that has a voice, is waiting for the maker's verdict. The full history is in
> `docs/worklog.md` and the reusable pipeline in `docs/PIPELINE.md`.

**모든 것에는 저마다의 결**

A film of twenty seconds. 결 (*gyeol*) is the Korean word for the grain of a thing: the grain of wood, the
weave of cloth, the ripple of water (물결), the run of a breath (숨결). The film goes through thirty-eight things
from Korea, and in every one of them a curve crosses the frame like a horizon: a royal tomb in Gyeongju at
dawn, a moon jar, a silicon wafer in the yellow light of a clean room, the skin of a drum, the roof of a car
body under welding sparks, a pot of ramyeon, a thatched roof in snow, the cloud under a rocket. Old and new
take turns. The cuts are hard and get faster, the horizon never moves, and each thing moves in its own way.

Three words stand on the horizon one after another, 모든 것에는 / 저마다의 / 결 ("in everything / its own /
grain"). The film ends on the tomb at night with 한국의 결 and Korea, and runs back into its first frame.

Languages: English (this file) · [한국어](README.ko.md) · [中文](README.zh.md)

![A frame of every shot of version 3, in order](docs/contact-sheet-v3.jpg)

## Where the idea comes from

The way the film is cut follows Anthropic's launch film for Claude Opus 5.5: hard cuts only, in every shot one
arc whose top sits on the same line of the frame, shots that get shorter, single words standing on the line.
We measured that film and took the numbers of its cut from it (`docs/rules.md`); the lengths of our 38 shots
are its lengths. None of its pictures, sound or words are used here, and this project has no connection with
Anthropic.

What is ours: the subject, the pictures, the movement, the words, the sound, and all the code in this
repository.

## Three versions

Versions 1 and 2 were built on another idea ("a moon rises everywhere"): the upper half of a round object in
the middle of the frame, on a flat colour, as a still. Put together, it was a row of objects. Nothing moved,
the arc was a different thing from the reference's horizon, and the lettering was plain. Version 3 starts
again from what was measured:

- the arc is a horizon that crosses the whole frame, and what stands on it and behind it tells what the thing
  is;
- every picture is a scene with light, depth and a place, not an object on a colour;
- every shot moves, and the camera never does;
- the words are set in a serif and stand on the line;
- there is sound: one plucked note on every cut, a drum where each word enters, a gong on the title.

`docs/worklog.md` has the whole story, with what went wrong.

## How it is made

| Step | What happens | With what |
|---|---|---|
| 1. Measure the reference | Where the cuts are, where the arc sits, how long each shot is, where the words enter | PostLumina (`scenes` analysis, QC), `tools/cuts.py`, `tools/arc.py`, `tools/measure_film.py` |
| 2. Choose the subjects | A list of Korean things whose own outline can be a horizon, each checked against what the real thing looks like | `prompts/candidates-v4.json` |
| 3. Write the prompts | One wording for the framing, the look and the no-lettering rule; the list only says what the thing is and where it is | `tools/prompt_sheet.py` → `prompts/candidates-v4.md` |
| 4. Make the pictures | One still per subject, made again when the arc, the thing or the look was wrong | OpenAI's image model, through the image tool built into Codex |
| 5. Lock the arc | Find the arc in each still and work out the crop that puts its top at the centre of the frame, at half height; scale and shift only. The crops are cut and scaled to 1920 x 1080: the start frames | `tools/arc.py`, `tools/lock.py`, `tools/lock_recipe.py`; PostLumina for the cropping |
| 6. Make them move | Each start frame becomes a clip of four seconds. The prompt says what moves and that the camera, the framing and the arc stay where they are | Veo 3.1 Lite (image to video) on fal, through `tools/gen_video.py` and `prompts/motion-v1.json` |
| 7. Choose the frames | From each clip, the run of frames in which the arc stays on the line and the most happens; then the arc is read again in that run and the clip is cropped where it sits off the line | `tools/clip_window.py` → `edits/cut-v3.json` |
| 8. Lettering | The three words and the two titles, drawn by code as a transparent layer | `tools/titles.py` |
| 9. Sound | Short recordings of a gayageum, a janggu and a jing are cut into single strokes, and the strokes are laid on the cuts | Lyria 3 on fal for the recordings (`tools/gen_music.py`, `prompts/sound-v1.json`); `tools/sound.py` and `edits/sound-v1.json` for the rest |
| 10. Assemble | Take each shot's frames out of its clip, join the shots with hard cuts, lay the lettering over the film, put grain over everything, add the sound | PostLumina, with the filter graphs written by `tools/film_graph.py` |
| 11. Check | Cuts on the right frames, arc on the line, no flashing, no dropped or repeated frames, loudness; one picture with a frame of every shot | `tools/measure_film.py`, PostLumina QC, `tools/contact_sheet.py` |

`docs/REPLICATE.md` has the commands. `docs/worklog.md` is the diary: every step, what it cost, which
PostLumina jobs ran and what was found, including what went wrong.

## What is in this repository

```
tools/     the gauges, the lock, the prompt composer, the callers of the models, the sound, the lettering
tests/     tests for all of the above (pytest)
prompts/   the subject lists, the picture prompts, the motion prompts and the sound prompts, every version
edits/     edit lists, lock recipes, hand-set lock hints, the score of the sound
docs/      the rules of the cut, how to replicate, the work log, a contact sheet of the film
costs/     every paid generation call, one line each
```

Pictures, clips, sound and renders are not in the repository (see `.gitignore`); they are made from the
files above.

## Requirements

- Python 3.11 or later with `numpy` and `pillow` (`pyproject.toml`); `pytest` for the tests.
- `ffmpeg` and `ffprobe` on the path.
- PostLumina, for the media jobs: bringing files in, cropping the stills, taking the shots out of the clips,
  joining, the finishing pass, loudness, QC.
- An image model for the pictures. Any model can be used with the prompts in `prompts/`.
- An account on fal for the clips and the recordings, with its key in the environment variable `FAL_KEY`.
- A Korean serif font. We used MaruBuri SemiBold by NAVER, which is published under the SIL Open Font
  License 1.1. The font file is not in this repository; `tools/titles.py` takes its path.

```
python -m venv .venv && .venv/bin/pip install numpy pillow pytest
.venv/bin/python -m pytest -q
```

## Models and money

| What | Model | Cost |
|---|---|---|
| Pictures in the film | OpenAI's image model, through the image tool built into Codex. The tool does not report the model's version | included in a subscription |
| Comparison of three image-to-video models on one shot | Veo 3.1 Lite, Kling 4.0 Flash, Seedance 2.5 Flash, all on fal | $1.69 |
| Movement: 37 more clips and two retakes (the 38th clip is the Veo clip of the comparison) | Veo 3.1 Lite on fal, 1080p, no sound, $0.05 a second | $8.00 |
| Recordings of three instruments and a background | Lyria 3 on fal, four recordings | $0.16 |
| Two more image-to-video models tried on one shot after the film was assembled (not in the film) | HappyWan and Seedance 2.5, both on fal, 720p | $2.09 |
| Twelve comparison pictures for version 1 (not in the film) | Seedream 5.5 on fal | $0.36 |
| Subject research, prompts, code, edit | Claude (Claude Code) | not counted |

Version 3 cost $9.85 in generation calls; with the comparison pictures of version 1 and the two later model
trials, the project stands at $12.30.

Every paid call goes through `tools/fal_client.py`, which looks up the price first, refuses to pass a cap per
batch, and writes a line to `costs/cost_log.jsonl` as soon as the service has accepted the request.

All pictures and all movement in the film are generated by AI, and so are the instrument recordings the sound
is cut from. No face of a person is shown, and nothing on screen is generated lettering: every letter is drawn
by code.

## Status

Version 3 is assembled: 38 shots, 502 frames, 20.08 seconds, with sound (`edits/cut-v3.json`,
`edits/sound-v1.json`).

Checked: the 37 cuts are on the frames of the edit list; the top of every arc sits on the line, within the
tolerance of rule 3 in `docs/rules.md` (ten shots carry a height correction); PostLumina's QC reports no
flashing risk, no repeated or dropped frames and no black or frozen picture.

Open:

- Nobody has listened to it yet. The sound was built and measured (-17.2 LUFS, true peak -1.0 dBTP), not
  heard, and whether the music is good is for a person to say.
- QC reads the drum strokes that fall on cuts as clicks. They are left as they are until someone has listened.
- The film is about 3 dB quieter than web video usually is. For posting there is a second file,
  `cut-v3-x.mp4`: the same picture, untouched, with the sound 3.25 dB louder and a limiter at -1.5 dBFS
  (-14.1 LUFS, true peak -1.5 dBTP). The limiter works on seven strokes, 0.06 % of the running time.
