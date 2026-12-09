# One-off builders

Scripts that wrote particular files of this film, or drafts of them, while it was being made. They are kept as a
record of how those files came to be. They are not maintained, have no tests, and hard-wire this film's file
names, shot ids and frame numbers. For reusable tools see `tools/README.md`.

| File | What it wrote |
|---|---|
| `build_cut_v5.py` | `edits/cut-v5.json` from `edits/cut-v4.json`: the 38 shots on a beat of 16 frames, their order, the second takes and the pushes. Reads `renders/cut-v4.mp4` (shot colours), the clips in `media/video-raw`, and the two lists below. Prints the plan; `--write` writes over `edits/cut-v5.json`. |
| `v5-new-clips.json` | Input of `build_cut_v5.py`: the second takes of four shots and the first clip frame used of each. |
| `v5-dark.json` | Input of `build_cut_v5.py`: the places in the film whose lettering is drawn dark. |
| `make_score.py` | Drafts of the second score (`edits/sound-v2.json`): writes a draft with a few knobs, builds its sound with `tools/sound.py` and profiles it with `tools/sound_profile.py`. |
| `make_fusion.py` | Drafts of the third score (`edits/sound-v3.json`), a beat made in code under recorded instruments: writes a draft, builds its sound, profiles it and checks it against the beat with `tools/beat.py`. |
| `make_jangdan.py` | `edits/sound-v4.json` from `edits/sound-v3.json`: a drum cycle in three, a three-tone mode and bent notes. |
| `make_arirang.py` | `edits/sound-v5.json` from `edits/sound-v3.json`: the zither riff replaced by the refrain of a folk song, bar by bar. |
| `grade_sim.py` | Nothing kept: tried a table of per-shot grades on the middle frames of version 3, printed the jumps at the cuts and looked for a better order. Needs an array of those frames (`v3-mids.npy`) that no script here writes. |

## How they were run

From the repository root, with the tools importable:

    PYTHONPATH=tools python history/builders/make_jangdan.py edits/sound-v3.json edits/sound-v4.json media/sound-raw
    python history/builders/make_arirang.py edits/sound-v3.json edits/sound-v5.json
    python history/builders/build_cut_v5.py [--write]
    GAUGE_SCRATCH=<folder> python history/builders/make_score.py NAME ['{"knob": value}']
    GAUGE_SCRATCH=<folder> python history/builders/make_fusion.py NAME ['{"knob": value}']
    GAUGE_SCRATCH=<folder> python history/builders/grade_sim.py TABLE.json NAME [places whose shots stay ...]

`GAUGE_SCRATCH` names the folder for drafts and cached readings; without it the system's temporary folder is
used. `make_jangdan.py` and `make_arirang.py` write over the file they are given. The first lines of each script
say more.
