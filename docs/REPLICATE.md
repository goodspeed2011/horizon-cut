# How to make the film again

Everything below is what we actually ran. Paths are relative to the repository. `python` means the Python of
the project's virtual environment.

The pictures and clips live in `media/` and the finished files in `renders/`; both are kept out of git.

## 1. The prompts

`prompts/candidates-v3.json` is the list of subjects. Each entry says what the thing is (`subject`), which part
of it makes the arc (`arc`), what is inside the arc and what is around it (`below`, `above`), what must stay
visible so that the thing is recognised (`recognise`), the light, and what the picture must not turn into
(`avoid`). The framing, the look and the no-lettering rule are added by code, in one wording for all pictures:

```
python tools/prompt_sheet.py prompts/candidates-v3.json --out prompts/candidates-v3.md
```

`prompts/candidates-v3.md` then has one prompt per picture, ready to paste. Lists v1 and v2 are kept as they
were written; v1 is the one that failed (see `docs/worklog.md`).

## 2. The pictures

One picture per prompt, landscape, as large as the model gives. Ours came from OpenAI's image model through the
image tool built into Codex, at 1536 x 1024. The maker looked at each picture once and made it again (at most
twice more) when it showed lettering or people, when the thing could not be recognised, or when the arc was not
a clean curve near the middle of the frame.

Any image model can be used. For a model on fal, `tools/gen_seedream.py` shows the pattern: the same prompt,
a price check before the call, a cap per batch, a line in `costs/cost_log.jsonl`.

The pictures are copied into `media/stills/` with a PostLumina `files` job (`op: copy`, with hash check).
Pictures that lie outside the project folder have to be registered with `add_files` first.

## 3. The lock

```
python tools/lock_recipe.py media/stills/*.png --out edits/lock-v2.json --hints edits/lock-hints-v2.json
```

For each picture this finds the arc and writes the crop rectangle that puts the top of the arc at the centre of
a 1920 x 1080 frame, at half height. It also prints what is wrong with a picture by the rules in
`docs/rules.md`: no arc found, an arc that is too small or too flat, a crop that must be enlarged by more than
1.5 times.

`edits/lock-hints-v2.json` holds what was decided by hand, per picture:

- `"top": [x, y]` sets the lock point, as shares of the picture. A picture whose outline has something
  standing on its top (the rim of a jar) can mislead the trace.
- `"extend_top": true` is for a picture whose arc sits high against one flat backdrop or an empty sky. Rather
  than cropping tighter and enlarging, rows of backdrop are added above the picture. The recipe row then has
  `pad_top`, and its crop is given in the taller picture.
- `"zoom"` asks for a larger enlargement than the smallest possible one.

The taller pictures are written to `media/extended/` (`tools/render_cut.py` makes them in memory and does not
need the files):

```
python tools/backdrop.py edits/lock-v2.json --stills media/stills --out media/extended
```

In version 2, 17 of the 35 pictures are extended, by 11 to 124 rows of the 1024.

## 4. The edit list

`edits/cut-v2.json` is written by hand: the shots in order with their length in frames, the three words at
the start with the frame each appears on, and the closing sequence. `tools/render_cut.py` documents the format.

## 5. Assembly with PostLumina

| Step | Job | Settings that matter |
|---|---|---|
| Crop and scale every plain still | one `expression` job: `crop`, then `scale` to 1920 x 1080 with `flags=lanczos`, then `setsar=r=1` | each picture's own rectangle goes in `items[].params` (`crop.x`, `crop.y`, `crop.w`, `crop.h`), taken from the lock recipe; the input is the taller picture from `media/extended/` where the recipe row has `pad_top`; output `png`, layout `flat`, into `media/locked-v2/` |
| Stills to clips | `insert` | `duration` = frames / 25, `fps` 25, 1920 x 1080; into `media/clips-v2/`. A 12-frame shot is `0.48`, an 8-frame shot `0.32` |
| Join | `join` | inputs in film order, `transition` `none`, `fps` 25 |
| Remove the empty sound track that `join` adds | `expression` with `map: []` | `libx264`, `crf` 14, `yuv420p`, `+faststart` |

The shots that carry lettering or move, and the closing sequence, are not stills. They are drawn by code from
the original pictures and the lock recipe, and handed to the join as clips. In version 2 these are the three
opening shots (film frames 0 to 74) and the last shot with the closing sequence (379 to 493):

```
python tools/render_cut.py edits/cut-v2.json --lock edits/lock-v2.json --stills media/stills \
    --font NanumMyeongjo.ttc --range 0-74 --out media/code-shots/v2-open-0-74.mp4
python tools/render_cut.py edits/cut-v2.json --lock edits/lock-v2.json --stills media/stills \
    --font NanumMyeongjo.ttc --range 379-493 --out media/code-shots/v2-end-379-493.mp4
```

(`--range` is the first and last film frame of the part, both included.) Work done outside PostLumina is
entered in it with `record_external_work`, so that the project's history is complete.

### Without PostLumina

`tools/render_cut.py` can render the whole film in one go from the stills and the lock recipe:

```
python tools/render_cut.py edits/cut-v2.json --lock edits/lock-v2.json --stills media/stills \
    --font NanumMyeongjo.ttc --out renders/cut-v2.mp4
```

It crops, scales and encodes with ffmpeg itself. Nothing is ever overwritten: if the output exists, it stops.

## 6. Checks

1. Frame count, frame rate and size of the finished file.
2. The cuts and the line: `python tools/measure_film.py renders/cut-v2.mp4 --scenes scenes.json --out film-v2.json`,
   where `scenes.json` is the answer of PostLumina's `scenes` analysis with `min_scene` 0.08. The tool also
   finds the cuts itself and says where the two lists differ; use both. On our film the `scenes` pass missed
   two real cuts between pictures of nearly the same brightness. For every shot the tool then measures where
   the top of the arc sits. A value away from the line is looked at by eye: on a jar or a rope-bound target
   the trace can pick an inner edge.
4. PostLumina `run_qc` with `thorough`: repeated or dropped frames, black or frozen picture, flashing risk,
   levels, loudness.
5. `python tools/contact_sheet.py renders/cut-v2.mp4 edits/cut-v2.json --out docs/contact-sheet-v2.jpg` puts a
   frame of every shot on one picture, read from the film itself.
6. A person watches it at normal speed. The steps above do not replace this.

## Tests

```
python -m pytest -q
```
