# Pitfalls

What went wrong while making the film, how it was found, and what to do instead. Each entry is from the
[worklog](worklog.md); the stage-by-stage method is in [PIPELINE.md](PIPELINE.md).

## Measuring the reference

**Measuring only where things are, not what the film does.**
Happened: on day one we measured the cuts and the curve and built on that. How shots move, how unlike
neighbouring shots are and what the sound does were measured only after the maker had turned versions down.
Found: version 3 was rejected for lacking tension; measured against the reference, its opening did not move (the reference's
first shot grows about 10 % a second), its neighbouring shots were alike (colour jump at the median cut 19.7
against 32.0), its sound rose 6.3 dB from first third to last (reference 8.4).
Do: run every gauge on the reference before the first prompt: cuts, curve, movement inside shots
(`tools/flow_sheet.py`), jump at the cuts (`tools/cut_contrast.py`), beat (`tools/beat.py`), sound
(`tools/sound_profile.py`).

**Reading numbers as positions, not as a look.**
Happened: versions 1 and 2 put the upper half of a round object on a flat colour, as stills.
Found: the numbers already said the curve's radius is 0.9 to 3.6 frame widths (a horizon, never a small circle)
and all three opening shots move. Version 2 was rejected and the work restarted.
Do: write down what each number means for the picture before choosing an idea.

**A scene detector misses cuts between similar pictures.**
Happened: PostLumina `scenes` found 11 of 12 cuts in a rehearsal and 33 of 35 in version 1.
Found: our own cut finder (`tools/cuts.py`) found all, on the expected frames.
Do: run two independent cut lists and require them to agree to the frame. Use `min_scene` 0.08; the default
of 1 s misses shots of a few frames.

## Picture generation

**Too close, and the thing is gone.**
Happened: list v1 asked for the curve to cross the whole frame, so subjects were shown so close that only an
edge was left. A royal tomb became a green hill; a diver's float could not be told from a buoy.
Found: the maker looked at the first pictures.
Do: in every subject, name what must stay visible to recognise it (`recognise`) and what the picture must not
turn into (`avoid`). What tells the viewer what a thing is stands on the curve and behind it.

**Objects on flat colour have no life.**
Happened: list v3 put round objects on plain backdrops. Locked one by one, every picture passed; the film was a
row of objects.
Do: every picture is a scene with a place and light.

**Asking again does not move the curve.**
Happened: in six subjects the top of the curve stayed in the upper third of the picture in all three tries with
the same prompt.
Do: set a retry limit (ours: two), then change the prompt, extend the backdrop (`tools/backdrop.py`) or drop the
subject.

**Pictures drawn wrong against the real thing.**
Happened: of the first twelve comparison stills, three were wrong: a curved tube over a diver's float, a
stepped lid on an iron cauldron, a jar in front of a white shape that is nothing.
Do: compare every picture with photographs of the real thing. Leave out subjects that cannot be drawn
truthfully (a lantern whose colours two encyclopedias disagree on; a night launch trail, which is straight in
real photographs).

**Small things at full size.**
Happened: a pale strip on a pillar could pass for a signboard.
Do: look at each picture as the locked frame the film will show, at full size, for lettering, faces and
anything like a sign or logo.

## Locking the curve

**Locking the fitted circle instead of the outline.**
Happened: on a leaf the top of the fitted circle is not on the outline; the locked frame was 9 px off.
Do: lock the top of the traced outline.

**The trace takes the wrong edge.**
Happened: a heap of cabbage behind a bowl, a window frame behind a fan, the inner edge of a glowing ring (3 % of
the frame height off). A flat jar rim has no single highest point (4 % of the width off centre).
Do: set the range of heights to search, or a lock point, by hand in `edits/lock-hints-*.json`. Four of 38
pictures needed it.

**A reading that is off where the eye is not.**
Happened: three shots measured 1.6 to 2.5 % off while their outer outline was on the line; the trace had picked
a pattern, the inside of a rim, a shoulder.
Do: look before you correct.

**A high curve forces a big enlargement.**
Happened: a mask showed only its forehead, a stone figure only its hat.
Do: continue a flat backdrop upward (`tools/backdrop.py`). Its first version repeated the top row and left
streaks; it cannot continue a backdrop that is not flat.

## Image-to-video drift

**The model creeps in on its subject.**
Happened: even with "camera locked" in the prompt, the video model zooms in slowly. A shot whose middle frame is
on the line ends several pixels off it. Four shots of version 3 crept; the shot-by-shot gauge had read one of
them wrong because it followed the picture on a screen, not the frame around it.
Found: with the first and last frame of every shot enlarged round the line (`tools/contact_sheet.py --strip
--ends`).
Do: check the ends of every shot, not the middle. Move to a steadier run of the clip or correct the height.

**Some subjects will not hold still.**
Happened: the first wafer take rose 156 px. A moon jar asked to turn lost its glaze in white flakes and drifted
44 px.
Do: hold the object in the prompt and move only the light; make a turn in code instead (`turn` in
`tools/film_graph.py`, which turns what lies under the curve about the centre of its circle, so the outline
stays put). Only a clean round outline that nothing crosses can be turned this way.

**Asking for film grain.**
Happened: one clip came back with scratches, dust and stars fading in and out.
Do: ask for a clean picture; put grain over the whole film once, at the end.

**Small movements read as stills.**
Happened: a drift of mist, a tremble of grass: several shots changed by less than 3 grey levels a frame.
Do: ask for one strong movement of the thing on the curve that starts at once and never stops. 8 of 9 such clips
made the film.

**Same first and last frame.**
Happened: giving HappyWan the start frame as the last frame too held the curve within 0.4 px, and nothing moved.
Do: don't use it to stabilise; it makes a still.

**Things bright across the curve mislead the reading.**
Happened: a stream of milk, splashes of rain, a dyke behind salt.
Do: search near the line only; write a crop only for a shot someone has looked at.

**A correction belongs to a take.**
Happened: a shot given a new clip kept the crop of the old one and sat 17 px low.
Found: by measuring the joined film.
Do: measure the joined film, always.

## Assembly and PostLumina limits

- **Silent clips first.** Joining clips that carry sound cut from a longer file gave a frame rate that is not
  constant (38 frames in 40 slots). Join silent clips; lay the sound in afterwards.
- **`expression` jobs take at most four inputs**, refuse filter options without names, take a clip only once,
  and could not bring in a layer written to the system's temporary folder. Build the film in three steps
  (shots, join, finish), name every option, write layers inside the project.
- **`crop` takes video only.** Crop stills with an `expression` job.
- **`join` adds an empty sound track** to silent clips; dropping it cannot be a stream copy.
- **QC flags that are not faults.** A drum stroke exactly on a cut is reported as a click; a bird folding its
  wings in two frames as a stray shot. Look at each flag before changing anything, and write down why it stays.
- **Movement labels.** `scenes` labels for still or moving shots were unreliable where only a small area moves;
  use `tools/cuts.py`.
- **A wrong font path** stopped the lettering at frame 288 and left a short file. `tools/titles.py` now reads
  the font before it writes anything; still count the frames of the layer before laying it over the film.
- **Try every step on five shots** before running the whole film.

## Sound and music

Most of the rounds were lost here.

**Composing from text.**
Happened: the scores of versions 7, 8 and 9 were built from written descriptions: what books say about a rhythm
and a mode, a folk tune from notation, our own wording of a style. Each matched its description. Each was
rejected on first listening (mechanical; no improvement on v6; no real reference behind it).
Do: the agent cannot hear whether music pleases. Find a real published piece that does what the score should
do, ask the maker before downloading it (name, source, size), use only a copy the maker is allowed to analyse,
measure it (`tools/pulse.py`, `tools/sound_profile.py`, PostLumina `loudness`), and keep it out of the film and
the repository. Ours were two published pieces that join Korean tradition with pop.

**Answering a rejection with more variants.**
Happened: after version 9 was rejected, a second round started on our own. The maker stopped it after two
pieces: another guess.
Do: stop. Find out why with evidence, give one recommendation, then quote the cost.

**Thinking instruments and scales carry a place.**
Happened: before v10, a blind listening model heard seven pieces. It named Korea for one: the one with a Korean
voice singing Korean words. The other six were not heard as Korean, among them a real Korean zither on a
first-rate record, the score of v6, a pentatonic hook, and Korean percussion with shouts. The model placed them
in other Asian traditions, and for one of them could not decide. Its answers as given are in [PIPELINE.md](PIPELINE.md) 5.3.
Do: for listeners who do not know the tradition, the voice and its words carry the place.

**Pulse from uneven cuts.**
Happened: version 4 put a stroke on almost every cut and had no pulse; the cuts fell like the reference's,
unevenly.
Do: name a beat in the edit list and cut to it (`tools/beat.py`). The reference itself has no steady beat;
cutting to one is a choice.

**Same stroke, same force.**
Happened: version 7 played one recorded drum stroke at one force on every beat. Correct by the book; to the
ear, mechanical.
Do: before a score goes out, check: a tune that can be hummed; a pulse that varies; a build, a peak and an
ending; no false-sounding tones; a place it is plainly from.

**Four gates before the maker hears a score.**
1. A blind listening model names the right place (`tools/blind_listen.py`, the same seven-point question for
   references and our own pieces).
2. It takes the piece for a professionally produced record.
3. Speech-to-text writes down the sung words (PostLumina `listen`, language given). Free, so run it first.
4. The strokes fall on the cuts (`tools/beat.py --sound`).
Passing them means fit to be heard, not good.

**Trusting the listener too far.**
Happened: in a piece asked to play a Korean low zither it named an instrument of another tradition
([PIPELINE.md](PIPELINE.md) 5.3), and its time stamps were off.
Do: trust its reading of origin, genre and production quality; not its time stamps or every instrument name.

**Results lost at the cap.**
Happened: the listening script wrote its file at the end, and a run that hit the batch cap wrote nothing.
Do: write each answer to disk as it arrives.

**A one-off onset detector.**
Happened: it read the two anchor points of the v10 piece about 30 ms early.
Found: the cut check.
Do: read anchors with the same stroke finder the cut check uses (`strokes` in `tools/beat.py`).

**Music models have no tempo field.**
Happened: asked for 94 bpm, pieces came at 92 to 96.
Do: read the real tempo with `tools/pulse.py` and tune by cents (v10: seven cents). Lay a piece almost as played,
with joins in silence or on a beat; `tools/sound.py` drops anything before time 0.

**Lyrics from a prompt-only model are garbled.**
Happened: the same lyrics came out clear from a model that takes a plan of sections with lines (ElevenLabs
Music) and garbled from one that takes only a prompt (Lyria 3.5).
Do: use the sectioned plan; check every word in a dictionary; say plainly what must not be in the piece.

**Content checks refuse words.**
Happened: "boom and die away" and "cracks of the stick" were refused for a drum; the request was counted.
Do: use plain wording; assume a refused request is billed.

## Prices and the service (fal)

- **Price lookup and bill disagree.** HappyWan's price list gives one price per second at 480p; a second at
  720p is billed as two. Seedance 2.5 is listed per thousand tokens, its page gives $0.473 a second at 720p,
  a little more than the frame size comes to. Count the larger figure.
- **The price lookup is rate-limited.** Called a dozen times in a row, it is refused for a while. Put calls into
  one run so the price is cached.
- **Timeouts may bill twice.** A request that times out before returning a job number may still have run. Send
  it again and note the possible extra charge.
- **A dropped connection is already paid.** Collect the result by its request address (`tools/gen_video.py
  --collect`); do not send it again.
- **Sizes differ.** Kling 4.0 Flash gives 1280 x 720 only; check the output size before comparing.

## Working between the maker and the agent

- **"Each frame is recognisable" is not a review.** Version 3 passed a shot-by-shot check and was still
  rejected for lacking tension. Judge the film as a moving thing against the reference, with numbers, and give a verdict.
- **Measurements do not replace watching.** Every version is watched by the maker at normal speed with sound.
- **Say what cannot be verified.** The agent can measure loudness, pitch, tempo and where strokes fall. It cannot
  hear whether music pleases. Write that limit in the worklog every time.
- **An unanswered quote is a no.** A spend that was asked about and not answered was blocked, and stayed blocked.
- **Change one thing at a time** in something the maker has accepted, so the two can be compared.
- **Give a verdict, not a list.** When the maker cannot choose between references, say which one to follow and
  why.
