# Stack

Every tool and service that was actually used, what it did here, and what it cost. Costs are from
[`costs/cost_log.jsonl`](../costs/cost_log.jsonl); details in [COSTS.md](COSTS.md).

## Agents

| Tool | What it did here | Cost |
|---|---|---|
| Claude Code | The agent that made the film: subject research and fact checks, prompts, all code in `tools/`, the tests, every PostLumina job, measuring, the edit lists and scores, the worklog. It quoted every spend and stopped for the maker's verdicts | subscription, not counted |
| A second agent session with the image tool built into Codex | Made the stills from written task sheets; the two sessions coordinated by messages. The pictures came back with a manifest and were brought into the project by PostLumina | subscription, not counted |

## Models

| Model | Where | What it did here | Calls | $ |
|---|---|---|---|---|
| OpenAI's image model | the image tool built into Codex | Every still in the film (subject lists v3 and v4), mostly 1536 x 1024. The tool does not report the model version | - | subscription |
| Seedream 5.5 | fal | 12 comparison stills at 3840 x 2160. None in the film | 12 | 0.36 |
| Veo 3.1 Lite | fal | Every clip in the film: image to video, 1920 x 1080, 4 s (one of 6 s), no sound | 49 | 10.00 |
| Kling 4.0 Flash | fal | One comparison clip (1280 x 720 only). Not chosen | 1 | 0.28 |
| Seedance 2.5 Flash | fal | One comparison clip at 1280 x 720. Not chosen: six times Veo's price at a smaller size | 1 | 1.21 |
| Seedance 2.5 | fal | One comparison clip on the wafer shot. Steadiest, but faded colours and the softest picture | 1 | 1.89 |
| HappyWan | fal | Two comparison clips on the wafer shot. Not adopted | 2 | 0.20 |
| Lyria 3 | fal | Six raw recordings (gayageum, janggu, jing, buk, kkwaenggwari, a background) that the v6 score is cut from; one request refused by the content check and counted; two whole pieces, not used | 9 | 0.36 |
| Lyria 3.5 | fal | Five whole pieces: two became v9 candidates (rejected), two belong to a stopped round, one with a voice failed the speech-to-text gate | 5 | 0.50 |
| ElevenLabs Music v2.5 | fal | Two pieces from a plan of sections with lengths and lyrics: v9 candidate c (rejected) and the score of v10 | 2 | 0.60 |
| `fal-ai/audio-understanding` | fal | Blind listening: the same seven-point question to references and our own sounds. Used only to listen; it made nothing in the film | 9 | 0.47 |

## Media

| Tool | What it did here | Cost |
|---|---|---|
| PostLumina | A local desktop media tool. Every media job of the project ran through it, and work done outside it was entered in its history with `record_external_work`. Jobs it ran: `add_files` and `files` (bring pictures and clips in with a hash check, rename, move, copy films to `renders/`); `probe` (frame count, rate, size); `scenes` (cut lists, `min_scene` 0.08); `watch` (contact sheets and single moments); `expression` (any ffmpeg filter graph: crop and scale stills, take runs of frames out of clips, grade, push in, turn, lay lettering and grain, tile pictures on a sheet); `insert` and `cut` (a still as a clip of exact length; exact runs of frames; mp3 excerpts); `join` (hard cuts, `transition` `none`); `audio` (new sound on a finished film without re-encoding the picture; gain and limiter); `loudness` (`measure_only`); `run_qc` (repeated and dropped frames, black or frozen picture, flashing risk, levels, loudness); `listen` (speech to text of sung words, and confirming that a piece had no speech) | local, no cost per job |
| ffmpeg, ffprobe | Read frames and sound for the Python gauges; the filter graphs that PostLumina's `expression` jobs ran | free |

What PostLumina could not do here, and what did it instead:

- `scenes` missed cuts between pictures of nearly the same brightness, and its still/moving labels were unreliable
  where only a small area moves: `tools/cuts.py`.
- `crop` takes video only: stills were cropped in an `expression` job.
- An `expression` job takes at most four inputs, refuses unnamed filter options, takes a clip only once, and could
  not bring in a layer from the system's temporary folder: the film is built in three steps, layers are written
  inside the project.
- `join` adds an empty sound track to silent clips; joining clips with sound cut from a longer file gave a frame
  rate that is not constant: the picture is joined silent and the sound laid in afterwards.
- QC reads a drum stroke on a cut as a click and a two-frame movement as a stray shot: each flag was looked at.
- No reading of whether cuts fall on a beat (`tools/beat.py`); the beat it read for music was half the tempo for
  one reference (`tools/pulse.py`); no reading of bars or key (`tools/pulse.py`, `tools/hear.py`); it cannot say
  what music sounds like (the listening model); it cannot lay strokes or stretches of a piece on beats
  (`tools/sound.py`).

## Code and data

| Tool | What it did here | Cost |
|---|---|---|
| Python 3.11+, numpy, pillow | Every tool in `tools/`: gauges, lock, prompt composer, model callers with the cost guard, lettering, sound | free |
| pytest | The test suite in `tests/` (over 300 tests) | free |
| MaruBuri SemiBold (NAVER, SIL Open Font License 1.1) | The Korean serif for all lettering, drawn by `tools/titles.py`. The font file is not in this repository | free |
| agent-browser (a command-line browser) | Looked up each sung word in the Standard Korean Language Dictionary | free |
