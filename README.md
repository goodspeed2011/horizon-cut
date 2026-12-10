# horizon-cut

![Ten shots of the film: the picture changes on every cut, the horizon stays where it is](docs/results/hero.gif)

**An AI agent made this 25-second match-cut film about Korea in two days. I did six things: say what I
wanted, choose, watch, approve the spending, listen, decide. The agent did the rest. Model calls cost $15.87.**

Languages: English (this file) · [한국어](README.ko.md) · [中文](README.zh.md)

## One line that never moves

38 shots, 37 hard cuts, 39 beats. In every shot something Korean makes a horizon: a royal tomb at dawn, a moon
jar, a silicon wafer, a pot of ramyeon, a tiger in a folk painting, the cloud under a rocket. The top of that
horizon sits on the same line of the frame from the first cut to the last. Three words stand on it one after
another: 모든 것에는 / 저마다의 / 결, *in everything, its own grain*.

![Twelve shots with the middle line drawn in: every horizon touches it](docs/results/line-sheet.jpg)

## Which score would you keep? Sound on.

Ten versions were made. I got down to two and could not choose. **The picture is the same, frame for frame.
Only the music differs**, so this needs sound.

https://github.com/user-attachments/assets/325247c4-943a-478f-b184-41ce90ce1de8

The clip plays the same ten seconds twice: first with score A, then with score B. The player starts muted:
click its speaker icon to hear the music.

**A (version 6).** A beat made in code, under single strokes of a gayageum, drums and gongs that a music model
recorded and the agent laid on the beats and cuts one by one. The beat stops dead for the tiger. It is the version I
lived with longest. A listening model that was told nothing did not hear it as Korean, and did not take it for
a professional record.

**B (version 10).** One whole piece from a music model: a woman sings old Korean exclamations
(얼씨구 절씨구 지화자 좋다), a man shouts back (얼쑤, 좋다), a hip-hop beat comes in late. The same listening
model called it "unmistakably from Korea" and "a professionally produced modern record". The tune moves little,
and the voice is a model's, not a singer's.

Tell me which one you would keep: reply to @goodspeed2011 on X, or vote in [Discussions](../../discussions/2).

The two full films are below, 25 seconds each, in 720p. The 1080p files are on the [Releases page](../../releases).

**A (version 6)**

https://github.com/user-attachments/assets/d9e15370-898d-4cd5-b15e-43964b524cc9

**B (version 10)**

https://github.com/user-attachments/assets/fe6b6577-4e61-4c5d-a2cc-836ab40119f9

## Why I did this

I wanted to know three things.

- Can an agent carry a craft-heavy film from an empty folder to a file I would post?
- What does the whole pipeline look like when every step is written down, with the money and the mistakes?
- Can the split be: the agent does the dirty work, I keep the taste and the wallet?

So far: the picture gave way to measurement. The music did not. The agent cannot hear, and it wrote three
scores by the book that I turned down on first listen. What fixed it was not a better prompt but a different
method (below).

## What the agent did, and what I did

**The agent** (Claude Code):

- measured the reference film frame by frame and wrote the rules of the cut from the numbers;
- researched and fact-checked 44 Korean subjects and wrote every prompt;
- wrote the tools in `tools/` and over 300 tests for them;
- locked the horizon of 38 pictures onto one line (within 6 pixels where the outline is clean, 11 where it is
  ragged, like fur or leaves), and caught video clips that crept off it by a fraction of a pixel a frame;
- cut ten versions, quoted every spend before making it, logged all 91 paid calls;
- ran every cut, crop, join, loudness pass and quality check, and wrote down what each one found.

![1: the generated still with the crop the agent worked out. 2: the horizon locked on the line. 3: the same shot moving, in the film](docs/results/lock-steps.jpg)

**I** said what I wanted, picked between options, watched every version at normal speed with the sound on,
said yes or no to each quote, listened to every score, and decided. Most versions did not pass my review:

| Version | What changed | Review notes |
|---|---|---|
| 1, 2 | Round objects on flat colours, stills, no sound | Rejected: static and lifeless; far from the reference |
| 3 | Start again: a real horizon, scenes with light, every shot moves | Rejected: lacks tension and momentum |
| 4 | New order, a grade per shot, push-ins | Rejected: uniform pacing, shots too short; the score has no Korean identity |
| 5 | Cut to a beat; the tiger held for two beats | Direction approved: a clear improvement |
| 6 | The moon jar turns, done in code | **Finalist** |
| 7 | Score rewritten from books on Korean rhythm | Rejected: mechanical, monotonous percussion; weaker than 6 |
| 8 | A folk tune taken from notation | Rejected: no improvement on 6; direction dropped |
| 9 | Three whole pieces from music models | Rejected: benchmark against a real reference track first |
| 10 | A Korean voice over a modern beat | **Finalist** |

![Version 2, rejected: kimchi on a white background. Version 6: hands making kimchi, the heap as the horizon](docs/results/v2-vs-v6.jpg)

## How the agent learned to "hear"

After the third rejected score the agent stopped composing and changed the method:

1. It measured two published pieces that join Korean tradition with pop (tempo, bass, loudness). Nothing of
   them is in the film.
2. It gave seven pieces to a listening model with the same neutral questions and no hints: where is this
   from, and does it sound like a professional record? Only one piece was heard as Korean: the one with a Korean voice
   singing Korean words. Instruments and scales did not carry the place.
3. It set four gates a score must pass before I hear it: heard as Korean; heard as a professional record;
   speech-to-text can write down the sung words; the hits fall on the cuts.

Version 10 is the first score that passed all four. Passing means fit to be heard. Whether it is good is still
my call, and now yours.

## What it cost

| | $ |
|---|---|
| Video clips for the film: Veo 3.1 Lite, 49 clips, 38 used | 10.00 |
| Four other video models, tried on one shot each | 3.58 |
| Music: recordings and whole pieces | 1.46 |
| Blind listening | 0.47 |
| Comparison stills | 0.36 |
| **91 paid calls** | **15.87** |

Not in that number: the Claude and OpenAI subscriptions I already had (the agent ran on one, the stills came
through the other), and my own time. One request timed out and may have cost another $0.10.

$7.45 of the $15.87 is in neither finalist. Most of it bought a decision, and each one is written up in
[docs/COSTS.md](docs/COSTS.md). Every spend was quoted to me first and capped in code.

## Eight things that went wrong

1. Framed too close, a thing stops being itself: a royal tomb became a green hill.
2. The video model creeps in on its subject even when told to hold still. Check the first and last frame of
   every shot, not the middle.
3. Asking a clip for film grain brought scratches, dust and stars. Add grain once, over the whole film.
4. Small movements read as stills. Ask for one strong movement that never stops.
5. A hit on every cut is not a pulse when the cuts are uneven. Name a beat and cut to it.
6. Scores written from rules about the music were rejected by ear. Find a real reference first.
7. To a listener who does not know the tradition, the voice carries the place. The instruments do not.
8. The price a model service reports is not always the price on its model page. One lookup gave a single
   number for every resolution, a quarter of the real 1080p price.

All of them, with how each was found: [docs/PITFALLS.md](docs/PITFALLS.md).

## Make one for your country

The method is not about Korea. Pick a subject, and your agent can follow the same steps:

- [AGENTS.md](AGENTS.md): instructions for an AI coding agent, with the places where it must stop and ask you.
- [tools/README.md](tools/README.md): every tool, what it reads, what it writes, whether it costs money.
- [docs/FINALISTS.md](docs/FINALISTS.md): exactly which files make v6 and v10, and how to build them again.
- [docs/PIPELINE.md](docs/PIPELINE.md): the method, stage by stage.

```
python -m venv .venv && .venv/bin/pip install numpy pillow pytest
.venv/bin/python -m pytest -q
```

If you make one, open an issue with a link, or tag @goodspeed2011 on X. I would like to see it.

## How it works

1. **Measure a reference film.** Where the cuts are, where the horizon sits, how shots move, how far the
   picture jumps at a cut. Two independent cut lists must agree to the frame.
2. **Choose subjects, write prompts.** Each subject names what must stay visible and what to avoid.
3. **Generate stills.** Checked against photographs of the real thing. No lettering, no faces.
4. **Lock the horizon.** Find the outline in each still and work out the crop that puts its top on the line.
   Scale and shift only.
5. **Make them move.** One image-to-video clip per shot, camera locked, one strong movement.
6. **Cut to a beat.** An edit list in JSON: shots, lengths, grade, push-in, turn.
7. **Titles.** Drawn by code as their own layer. Nothing on screen is generated lettering.
8. **Join.** Hard cuts only. Then measure the joined film, not the parts.
9. **Score.** Four gates before a person hears it.
10. **Loudness and quality check.** About -14 LUFS, no flashing risk, every flag explained.
11. **Watch.** Normal speed, sound on. No measurement replaces this.

## What I used

- **Claude Code** as the agent, and a second agent session that made the stills with the image tool in Codex.
- **fal** for the paid models: Veo 3.1 Lite for every clip in the film, Lyria 3 and ElevenLabs Music for the
  music, an audio-understanding model for the blind listening, and six more models that were tried and not
  kept.
- **PostLumina** for every media job: cut detection, crops, joins, loudness, quality checks, reading the sung
  words. It is a desktop media tool I am building, and this film was also a field test for it. What it could
  not do is listed next to what it did.
- **ffmpeg**, **Python** with numpy and pillow, and the MaruBuri typeface by NAVER (SIL Open Font License).

Each one, with what it did here and what it cost: [docs/STACK.md](docs/STACK.md).

## What is in this repository

```
AGENTS.md          how an agent makes a new film with this repo
tools/             the tools, with a catalog in tools/README.md
tests/             pytest suite for the tools
prompts/           subject lists, picture, motion and music prompts, every version
edits/             edit lists, lock recipes, scores, every version
costs/             cost_log.jsonl: every paid call, one line each
docs/              FINALISTS, PIPELINE, PITFALLS, COSTS, STACK, rules, worklog, results/
history/builders/  one-off scripts that built particular versions, kept as a record
```

Pictures, clips, sound and renders are not in git. The finished films are on the Releases page.

## Not affiliated with Anthropic

The way of cutting follows Anthropic's launch film for Claude Opus 5.5: hard cuts only, one horizon locked on
the same line in every shot, single words standing on that line. The agent measured that film and took the
numbers of its cut from it. None of its pictures, sound or words are used here, and this project has no
connection with Anthropic.

## AI-generated content

All pictures, all movement and all music in the film are generated by AI models (listed in
[docs/STACK.md](docs/STACK.md)). No face of a person is shown. Every letter on screen is drawn by code. The
sung words are old Korean exclamations, each checked in the Standard Korean Language Dictionary.

## License

Code: MIT (see [LICENSE](LICENSE)). Documentation, prompts and edit lists: CC BY 4.0. The films and pictures
made by the models are not covered by either license; the terms of the models listed in
[docs/STACK.md](docs/STACK.md) apply to them.
