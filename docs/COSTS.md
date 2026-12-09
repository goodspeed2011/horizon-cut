# Costs

Every paid call of the project, from [`costs/cost_log.jsonl`](../costs/cost_log.jsonl). Amounts are US dollars,
as counted by `tools/fal_client.py` before each call was sent. All paid calls went to fal.

**Logged total: $15.87 over 91 calls.**

Not in that figure:

- One request to Lyria 3.5 timed out before the service returned a job number and was sent again. Only the
  second is logged. If the first ran on the service's side, the bill is $0.10 higher.
- The stills in the film came from OpenAI's image model through the image tool built into Codex, under a
  subscription. No per-picture cost.
- The agent (Claude Code) runs under a subscription. Not counted.
- PostLumina, ffmpeg and the Python tools run locally. No cost per job.

## By phase

### Comparison stills

| Batch | Model | Calls | $ |
|---|---|---|---|
| `A-seedream-v1` | Seedream 5.5, text to image, 3840 x 2160, one try each | 12 | 0.36 |

### Video model comparisons

| Batch | Model | Calls | $ |
|---|---|---|---|
| `C-video-compare` | Veo 3.1 Lite, 4 s at 1920 x 1080 (this clip is in the film) | 1 | 0.20 |
| `C-video-compare` | Kling 4.0 Flash, 3 s at 1280 x 720 | 1 | 0.28 |
| `C-video-compare` | Seedance 2.5 Flash, 4 s at 1280 x 720 | 1 | 1.21 |
| `D-happy-wan-test` | HappyWan, two clips of 2 s at 1280 x 720 | 2 | 0.20 |
| `E-seedance-test` | Seedance 2.5 (full), 4 s at 1280 x 720 | 1 | 1.89 |
| | **Phase total** | **6** | **3.78** |

### Motion clips

All Veo 3.1 Lite, image to video, 1920 x 1080, no sound, $0.05 a second.

| Batch | What | Calls | $ |
|---|---|---|---|
| `D-video` | first motion list: 36 clips of 4 s, one of 6 s | 37 | 7.50 |
| `D-video-retry` | two retakes (the wafer; the tomb at night) | 2 | 0.50 |
| `F-motion-2` | second motion list: one strong movement per shot | 7 | 1.40 |
| `I-motion-3` | the rest of the second list (the tiger, the celadon) | 2 | 0.40 |
| | **Phase total** | **48** | **9.80** |

With the comparison clip above, Veo 3.1 Lite made 49 clips for $10.00. 38 of them are in the film.

### Music

| Batch | Model | Calls | $ |
|---|---|---|---|
| `E-sound` | Lyria 3: gayageum, janggu, jing, a quiet background | 4 | 0.16 |
| `G-sound-2` | Lyria 3: buk, kkwaenggwari; one request refused by the content check and counted | 3 | 0.12 |
| `K-score` | Lyria 3.5, four whole pieces (two for version 9, two of a round that was stopped) | 4 | 0.40 |
| `K-score` | Lyria 3, two whole pieces | 2 | 0.08 |
| `K-score` | ElevenLabs Music v2.5, one piece of 27.9 s (version 9 c) | 1 | 0.28 |
| `N-voice` | ElevenLabs Music v2.5, one piece of 32 s with a voice (the score of version 10) | 1 | 0.32 |
| `N-voice` | Lyria 3.5, one piece with a voice | 1 | 0.10 |
| | **Phase total** | **16** | **1.46** |

### Listening

All `fal-ai/audio-understanding`, $0.01 per 5 seconds of sound.

| Batch | What was heard | Calls | $ |
|---|---|---|---|
| `L-listen` | the three candidates of version 9, the score of version 6, one piece of the stopped round | 5 | 0.26 |
| `M-listen-ref` | the two published references | 2 | 0.09 |
| `N-voice` | the piece with a voice, the finished film of version 10 | 2 | 0.12 |
| | **Phase total** | **9** | **0.47** |

### Summary

| Phase | Calls | $ |
|---|---|---|
| Comparison stills | 12 | 0.36 |
| Video model comparisons | 6 | 3.78 |
| Motion clips | 48 | 9.80 |
| Music | 16 | 1.46 |
| Listening | 9 | 0.47 |
| **All** | **91** | **15.87** |

## What is in each finalist

Both finalists share the picture: 38 Veo 3.1 Lite clips (37 of 4 s and one of 6 s, $7.70 of the $10.00 spent on
that model) and stills from a subscription.

- **v6** adds the six Lyria 3 recordings its strokes are cut from (gayageum, janggu, jing, buk, kkwaenggwari, a
  quiet background): $0.28, with one refused request that was counted.
- **v10** adds one ElevenLabs Music piece: $0.32.

## Money that bought nothing in the film

$7.45 of the $15.87 is in neither finalist. Most of it bought a decision.

| What | $ | What it taught |
|---|---|---|
| 12 Seedream 5.5 comparison stills | 0.36 | The first framing was too close: a royal tomb became a green hill, a diver's float could not be told from a buoy. Three of twelve were drawn wrong against the real thing. The whole first subject list was thrown away |
| Kling 4.0 Flash and Seedance 2.5 Flash on one shot | 1.49 | Veo 3.1 Lite held the framing and the curve, was the only one run at 1920 x 1080 and cost least. Comparing on one shot before buying 38 was worth it |
| HappyWan on one shot, two clips | 0.20 | From the start frame alone the wafer rose 33 px in two seconds. Given the start frame as the last frame too, the curve held within 0.4 px and nothing else moved: a still. Softer than Veo when enlarged |
| Seedance 2.5 (full) on one shot | 1.89 | The steadiest model tried (the top sank 6 px in four seconds), but a glare crossed the wafer, the colours faded, and it was the softest picture (3 Mbit/s). Steadiness alone does not decide |
| 11 Veo clips replaced or turned down | 2.30 | Two first takes failed (the wafer rose 156 px; the night tomb came back with scratches and stars after the prompt asked for grain). Eight clips were replaced by clips asking for one strong movement, because their shots barely moved. One moon-jar clip lost its glaze in white flakes; the turn of the jar was then made in code, for free |
| Five whole pieces for version 9 (three became candidates a, b, c; the two from Lyria 3 were never laid on the film) and three listenings | 0.71 | Pieces written from our own descriptions of a style were all rejected by ear. None of the three candidates was heard as plainly Korean: the listening model placed two in other Asian traditions and could not decide on the third (its answers as given: `docs/PIPELINE.md` 5.3) |
| A second round started without a reference, and its listening | 0.26 | The maker stopped it after two pieces: another guess. After a rejection, stop and find out why |
| Lyria 3.5 piece with a voice | 0.10 | Speech-to-text caught one garbled line. A model that takes a plan of sections with lyrics (ElevenLabs) sang words that could be written down |
| Listening to the references and to v6 | 0.14 | The finding that set the direction of v10: of the pieces heard, only the one with a Korean voice was heard as Korean; v6 was not heard as Korean (the answers as given: `docs/PIPELINE.md` 5.3) |

## How the money was handled

- **Quote before every spend**: the model, the resolution, the count or seconds, the unit price, the total, and
  how many retries the total allows. Nothing was generated before the maker said yes to that quote. A quote
  that was asked and not answered counts as no.
- **A cap per batch, in code**: `tools/fal_client.py` looks up the price, adds what the batch has already
  spent, and refuses the call before sending if the sum would pass `FAL_BATCH_CAP_USD` (2.0 if not set). Every
  approved spend gets its own batch name.
- **Log every call**: one line per call in `costs/cost_log.jsonl`, written as soon as the service accepts the
  request. The request addresses go to `costs/requests.local.jsonl`, which stays out of git, so that a result
  lost on a dropped connection can be collected instead of paid for again.
- **An approved amount is not a target.** The project's overall cap was $21. Approved remainders were not
  reused for a new idea without a new quote.
- **Compare on one shot before buying a set.**
