# The two finalists

Version 6 and version 10 have the same picture, frame for frame (the picture streams have the same checksum).
Only the sound differs. This file lists every file each one is made of and the commands that build it.

The numbers in the file names do not follow the film's versions: the edit list, the lock and the scores were
numbered on their own as they changed. That is why this list exists.

**What can and cannot be rebuilt exactly.** The edit list, the scores and the specs below are exact: run on the
same pictures, clips and recordings, they give the same film. The models are not deterministic. Run the same
prompts again and you get new pictures, new clips and new recordings. Then the frame numbers (`from`) and the
crops in the edit list no longer fit, and stages 2.5 to 2.7 of `docs/PIPELINE.md` have to be run again on the
new material. The pictures, clips and recordings themselves are not in this repository.

## Version 6

| Part | File | What it is |
|---|---|---|
| Subjects and picture prompts | `prompts/candidates-v4.json` → `prompts/candidates-v4.md` | 44 subjects; 38 of their pictures are in the film |
| Pictures | none in git | made with OpenAI's image model through the image tool in Codex, mostly 1536 x 1024 |
| Lock | `edits/lock-v3.json`, with `edits/lock-hints-v3.json` | the crop that puts each picture's horizon on the line; the hints set by hand where the trace took the wrong edge. Made for film version 3; every later version uses the same start frames |
| Movement, first list | `prompts/motion-v1.json` | 28 clips are first takes from this list and one, the night tomb, is a retake. The 30th, the ramyeon, is the Veo clip of the comparison of video models that came before it |
| Movement, second list | `prompts/motion-v2.json` | 8 clips: the tomb at dawn, the wafer, the bingsu, the celadon, the tiger painting, the gat, the tea field, the propeller. Its moon-jar clip was turned down |
| Edit list | `edits/cut-v6.json` | 38 shots on a beat of 16 frames: clip, first frame, length, crop, grade, push-in; the turn of the moon jar; the lettering; the loop |
| Lettering | inside `edits/cut-v6.json` (`lettering`) | the same as version 5; drawn by `tools/titles.py` with MaruBuri SemiBold |
| Raw recordings | `prompts/sound-v1.json` (janggu, gayageum, jing, a quiet background) and `prompts/sound-v2.json` (buk, kkwaenggwari) | six recordings from Lyria 3, all six used |
| Score | `edits/sound-v3.json` | the beat made in code (kick, bass, claps, hats, a snare roll) and the recordings cut into strokes on beats and cuts; written for film version 5, whose cuts are the same |

How a clip name tells you where it came from: `<shot>-veo-lite.mp4` is the first take, `-b` and `-c` are later
takes. The batches are in `costs/cost_log.jsonl`: `C-video-compare` (the ramyeon clip), `D-video` (first list),
`D-video-retry` (the night tomb, `h44-…-b`; the wafer retake `h03-…-b` is no longer used), `F-motion-2` and
`I-motion-3` (second list).

### Build version 6

Commands are run from the repository root; `python` is the project's virtual environment. Every tool refuses to
write over a file that exists, and paid tools need a quote approved first (`AGENTS.md`).

1. Prompts for the pictures:

   ```
   python tools/prompt_sheet.py prompts/candidates-v4.json --out prompts/candidates-v4.md
   ```

2. Pictures: one per prompt from an image model, into `media/stills-v4/` (PostLumina `add_files`, then a `files`
   job, copy with a hash check).

3. Lock, then crop and scale every picture to 1920 x 1080 with one PostLumina `expression` job, each picture's
   rectangle in `items[].params` (`docs/REPLICATE.md` section 3):

   ```
   python tools/lock_recipe.py media/stills-v4/*.png --arc horizon \
       --hints edits/lock-hints-v3.json --out edits/lock-v3.json
   ```

4. Clips, four seconds each at 1920 x 1080 ($0.20 each with Veo 3.1 Lite; the last shot is six seconds,
   `--seconds 6`):

   ```
   FAL_BATCH_CAP_USD=<approved> python tools/gen_video.py prompts/motion-v1.json --model veo-lite \
       --ids <shot ids> --frames media/start-frames --out media/video-raw --batch <name>
   FAL_BATCH_CAP_USD=<approved> python tools/gen_video.py prompts/motion-v2.json --model veo-lite \
       --ids h01-daereungwon-dawn h03-wafer h25-bingsu h05-celadon h14-hojakdo h21-gat h13-tea-field \
       h08-propeller --frames media/start-frames --out media/video-raw --batch <name>
   ```

   `--dry-run` prices a batch and sends nothing. A second take of a shot gets the next free name (`-b`, `-c`).

5. Frames of each shot. For every shot the edit list names its clip and the first frame it uses (`clip`,
   `from`); with our clips, `edits/cut-v6.json` is ready as it is. On new clips those frames no longer fit: copy
   the edit list, take `from` out of every shot (and `clip` where it names a take you do not have), and let the
   tool choose again (`docs/PIPELINE.md` 2.7). It prints the run it chose for each shot and what it found wrong;
   `--write` writes `clip` and `from` into the copy. Then see where the cuts fall on the beat:

   ```
   python tools/clip_window.py edits/cut-new.json --clips media/video-raw --model veo-lite --write
   python tools/beat.py edits/cut-new.json
   ```

6. Lettering:

   ```
   python tools/titles.py edits/cut-v6.json --font <path>/MaruBuri-SemiBold.otf --out media/titles/v6-titles.mov
   ```

   The font file is not in this repository (`docs/STACK.md`).

7. Raw recordings and the sound:

   ```
   FAL_BATCH_CAP_USD=<approved> python tools/gen_music.py prompts/sound-v1.json \
       --ids janggu gayageum jing bed --out media/sound-raw --batch <name>
   FAL_BATCH_CAP_USD=<approved> python tools/gen_music.py prompts/sound-v2.json \
       --ids buk kkwaenggwari --out media/sound-raw --batch <name>
   python tools/sound.py edits/cut-v6.json edits/sound-v3.json --raw media/sound-raw \
       --out media/sound/v6-sound.wav
   ```

   New recordings play different notes at different times: the stroke numbers in the score fit ours only.
   `python tools/sound.py --strokes media/sound-raw/gayageum.mp3` lists the strokes of a recording.

8. The filter graphs:

   ```
   python tools/film_graph.py edits/cut-v6.json --titles --grain 8 > film-graph.json
   ```

9. Assembly in PostLumina, in three steps (`docs/PIPELINE.md` 2.9):
   - shots: one `expression` job for the 32 plain shots, one for each of the five shots with a push-in or a
     turn (the tomb at dawn, the moon jar, the wafer, the celadon, the tiger), one for the last shot, which
     dissolves into the frames before the first;
   - `join`, `transition` `none`, in the order of the edit list;
   - finish: one `expression` job that lays the lettering over the film, grain over everything, and the sound.

   That gives the master: 624 frames, 25 frames a second, -17.2 LUFS.

10. The file for posting: `loudness` with `measure_only`, then one `audio` job on the master: `gain` 3.4 dB,
    `limit` true, `limit_ceiling` -1.5, `bitrate` 256k, `v6-sound.wav` as the `replace` attachment. The picture
    is copied, not encoded again. Ours: -14.0 LUFS, true peak -1.2 dBTP.

11. Checks (`docs/PIPELINE.md` 2.9 and 2.12): `scenes` with `min_scene` 0.08 and
    `python tools/measure_film.py` must find every cut on the frame of the edit list and every arc on the line;
    `python tools/contact_sheet.py <film> edits/cut-v6.json --out <picture> --strip 120 --ends` shows the band
    round the line in the first and last frame of every shot; then `run_qc` with `thorough`. Two flags are
    expected and explained in `docs/worklog.md`:
    a gong stroke on the cut to the tiger read as a click, and the magpie in the painting folding its wings in
    two frames read as a stray shot.

## Version 10

The picture of version 6, untouched. The sound:

| Part | File | What it is |
|---|---|---|
| Piece prompt | `prompts/sound-v5.json`, `piece-voice-el` | a plan of sections with lengths and lyric lines for ElevenLabs Music v2.5: a woman sings old Korean exclamations of delight, a man answers with shouts, a hip-hop beat comes in late. The other entry, `piece-voice-l35`, failed the words gate and is not used |
| Spec | `edits/piece-v7.json` | which stretches of the piece go on which beats of the film: its beat (0.6373 s), its first beat, four stretches |
| Score | `edits/sound-v7.json` | written from the spec by `tools/lay_piece.py` |

### Build version 10 from version 6

1. The piece ($0.32 with ElevenLabs Music v2.5):

   ```
   FAL_BATCH_CAP_USD=<approved> python tools/gen_music.py prompts/sound-v5.json \
       --ids piece-voice-el --out media/sound-raw --batch <name>
   ```

2. Gates 1 to 3 on the piece before anything else is built: PostLumina `listen` in Korean writes down the sung
   words (free, so first); then

   ```
   FAL_BATCH_CAP_USD=<approved> python tools/blind_listen.py listen-piece.json \
       voice=media/sound-raw/piece-voice-el.mp3 --batch <name>
   ```

   names the place and says whether it sounds like a professionally produced record.

3. Its beat, and the tuning that brings it to the film's beat (0.64 s):

   ```
   python tools/pulse.py media/sound-raw/piece-voice-el.mp3 --near 94 --to 0.64
   ```

   A new piece has its own beat and its own sections: write a new spec with those numbers and the stretches to
   use. Read the anchor points (a drum stroke, the first beat of a groove) with the stroke finder of
   `tools/beat.py`, not by ear.

4. The score and the sound:

   ```
   python tools/lay_piece.py edits/piece-v7.json edits/sound-new.json
   python tools/sound.py edits/cut-v6.json edits/sound-new.json --raw media/sound-raw \
       --out media/sound/v10-sound.wav
   ```

   With our piece, `edits/sound-new.json` comes out the same as `edits/sound-v7.json` (checked).

5. One PostLumina `audio` job on the film of version 6: `gain` 4 dB, `limit` true, `limit_ceiling` -1.5,
   `v10-sound.wav` as the `replace` attachment. Ours: -14.2 LUFS, true peak -1.45 dBTP, loudness range 19
   (the voice alone at the start, the full beat at the end).

6. Gate 4, and the checks:

   ```
   python tools/beat.py edits/cut-v6.json --sound renders/cut-v10-x.mp4
   ```

   Ours: the drum stroke on the cut to the tiger at 0 ms, the strokes of the beat within -4 to +11 ms, a stroke
   on 32 of 37 cuts. Then the blind listening on the finished film and `run_qc`.

## The files on the Releases page

| File | Made from | How |
|---|---|---|
| `horizon-cut-korea-v6.mp4` | the posting file of version 6 | PostLumina `expression` job: H.264, CRF 21, the sound copied |
| `horizon-cut-korea-v10.mp4` | the posting file of version 10 | the same job |
| `horizon-cut-korea-ab.mp4` | both posting files | PostLumina `expression` job: beats 8 to 24 (frames 128 to 383) of version 6, then the same frames of version 10, a letter A or B drawn on each |

For the videos in the README, all three were made again at 1280 x 720 (H.264, CRF 27, AAC 160k, one saved
PostLumina recipe), 8.6 to 9.5 MB each: GitHub plays a video in a README only up to 10 MB.

The pictures in `docs/results/` were made by PostLumina `expression` jobs, from the posting file of version 6
unless named otherwise:
`hero.gif` (frames 128 to 287, every second frame), `line-sheet.jpg` (twelve frames with the middle line drawn
in), `contact-sheet-v6.jpg` (one frame on every beat), `lock-steps.jpg` (a generated picture, its start frame and a
frame of the film), `v2-vs-v6.jpg` (a frame of the film of version 2 next to one of version 6), `v6-poster.jpg` and
`social-preview.jpg` (frame 264, the tiger).

## Every other file in `edits/` and `prompts/`

| File | Belongs to |
|---|---|
| `prompts/candidates-v1.json`, `.md` | list v1, 31 subjects: comparison pictures of some of them (12 from Seedream 5.5, 9 from OpenAI's image model), then the list was thrown away |
| `prompts/candidates-v2.json`, `.md` | list v2: written, never made |
| `prompts/candidates-v3.json`, `.md` | list v3: the pictures of film versions 1 and 2 |
| `edits/cut-test12.json`, `edits/lock-test12.json` | the rehearsal before version 1 |
| `edits/cut-v1.json`, `lock-v1.json`, `lock-hints-v1.json` | film version 1 |
| `edits/cut-v2.json`, `lock-v2.json`, `lock-hints-v2.json` | film version 2 |
| `edits/cut-v3.json` | film version 3 |
| `edits/sound-v1.json` | the score of film version 3 |
| `edits/cut-v4.json`, `edits/sound-v2.json` | film version 4 |
| `edits/cut-v5.json` | film version 5 (its score is `edits/sound-v3.json`, as in version 6) |
| `edits/sound-v4.json` | the score of film version 7 |
| `edits/sound-v5.json` | the score of film version 8 |
| `prompts/sound-v3.json` | the whole pieces of film version 9 |
| `edits/piece-v6-a.json`, `-b`, `-c` → `edits/sound-v6-a.json`, `-b`, `-c` | film version 9, candidates a, b and c |
| `prompts/sound-v4.json` | the round that was stopped after version 9; nothing of it is in any film |
