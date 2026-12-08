# Gauges and one-off builders

Helper scripts written while the film was made. They are less general than the tools one folder up: most were
written for one question or one file, and only `make_kscore.py` has tests (`tests/test_lay_piece.py`).
All are run from the repository root. Those that import a tool need `PYTHONPATH=tools`; the first lines of each
script give its command. `docs/PIPELINE.md` says where each belongs in the work.

## Sound

| Script | What it does |
|---|---|
| `sound_profile.py` | Prints a profile of a soundtrack in numbers: level by half second, spread of the level, energy by band, strokes a second, the steadiest pulse, the build from first third to last, and with a cut list how many cuts carry a stroke. Writes nothing. |
| `hear.py` | Prints the strongest tone of every half beat of a piece and the key its tones fit best, read from the spectrum. Writes nothing. |
| `blind_listen.py` | Sends each sound file to a listening model (`fal-ai/audio-understanding`) with one fixed question in seven points and writes the answers to a JSON file after every answer. Every call costs money and goes through `tools/fal_client.py`. |
| `make_kscore.py` | Writes a score for `tools/sound.py` from a short spec: which stretches of a played piece go on which beats of the film. The specs are `edits/piece-v6-a.json`, `-b`, `-c` and `edits/piece-v7.json`. Stops if the score exists. |
| `make_score.py` | Draft builder for the second score (`edits/sound-v2.json`): writes a draft with a few knobs into a scratch folder, builds its sound and profiles it. |
| `make_fusion.py` | Draft builder for the third score (`edits/sound-v3.json`), a beat made in code under recorded instruments: writes a draft into a scratch folder, builds its sound, profiles it and checks it against the beat. |
| `make_jangdan.py` | Wrote `edits/sound-v4.json` from `edits/sound-v3.json`: a drum cycle in three, a three-tone mode and bent notes. Run again, it writes over the file it is given. |
| `make_arirang.py` | Wrote `edits/sound-v5.json` from `edits/sound-v3.json`: the zither riff replaced by the refrain of a folk song, bar by bar. Run again, it writes over the file it is given. |

## Picture

| Script | What it does |
|---|---|
| `flow_sheet.py` | For every shot of a film: how the picture above and below the middle line slides, turns and grows, fitted to the movement of patches. Writes a JSON file and sheets of the middle frames with the movement drawn in. |
| `track_clip.py` | Follows the arc through every frame of a clip and prints where its top sits, in pixels of a 1080-high frame; `--json` saves every reading. |
| `measure_clip.py` | Prints how much a clip moves and how much fine detail it keeps next to its start frame. The part it reads detail from is set for the wafer shot. Writes nothing. |
| `grade_sim.py` | Applies a table of per-shot grades to the middle frames of version 3, prints the jumps at the cuts and looks for a better order. It needs an array of those frames (`v3-mids.npy`) in the scratch folder; no script here writes that array. |
| `build_cut_v5.py` | Wrote `edits/cut-v5.json` from `edits/cut-v4.json`: the 38 shots on a beat of 16 frames, their order, the second takes and the pushes. Reads `v5-new-clips.json` and `v5-dark.json` beside it. With `--write` it writes over `edits/cut-v5.json`. |

## Data

| File | What it is |
|---|---|
| `v5-new-clips.json` | For `build_cut_v5.py`: the second takes of four shots and the first frame used of each. |
| `v5-dark.json` | For `build_cut_v5.py`: the places in the film whose lettering is drawn dark. |

The scratch folder of `make_score.py`, `make_fusion.py`, `grade_sim.py` and `build_cut_v5.py` is named by the
environment variable `GAUGE_SCRATCH`; without it they use the system's temporary folder.
