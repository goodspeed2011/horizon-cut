"""Build the sound of the film from raw recordings: single strokes and notes laid exactly on the cuts.

    python tools/sound.py --strokes media/sound-raw/gayageum.mp3
    python tools/sound.py edits/cut-v3.json edits/sound-v1.json --raw media/sound-raw --out media/sound/v3-sound.wav

The raw recordings are slow solo playing (tools/gen_music.py). This tool finds every stroke in a recording, cuts
it out as a note of its own, and lays notes on the film by frame number, so each cut gets its note on the very
frame where the picture changes. `--strokes` lists what it finds in one recording: where each stroke starts, how
long it rings, its pitch and its level. The numbers it prints are the numbers the score uses.

The score (edits/sound-v*.json) is a list of layers. Every layer names its "source" (a file in --raw) and may
have "tune" (semitones up or down, to bring recordings made apart into one key) and "max_len" (seconds).

    {"kind": "cuts", "source": "gayageum.mp3", "shots": [0, 36], "notes": [0, 28, 7], "gain": [0.4, 1.0], "pan": 0.2}
        one note on the first frame of every shot from the first to the last named, both included. "notes" names
        the stroke for each shot in turn; when it is left out the strokes are used in the order they were played
        ("order": "pitch": from low to high), and again from the start when they run out. All notes are brought
        to the same level first; the level then goes evenly from the first gain to the second. "pan" puts the
        notes by turns to the left and to the right by that much. "skip" lists shots that get no note.
    {"kind": "at", "source": "janggu.mp3", "frames": [218, 267], "notes": [59, 59], "gain": [0.5, 0.6]}
        named strokes on named frames.
    {"kind": "span", "source": "jing.mp3", "start": 21.9, "length": 8.0, "frames": [399], "gain": [1.0]}
        a stretch of a recording as it is, laid on each named frame; "fade": [in, out] in seconds.

A layer with a source may also have "bright": decibels by which everything above 2.5 kHz is raised
("bright_from" names another frequency).

A "cuts" or "at" layer may have "bends", one entry for each of its notes in turn (null for a note left as it
is): {"fall": 1} lets the note break and fall a semitone just after it is struck, {"shake": 0.8} makes its
pitch sway upward and back. This is what the left hand does on a Korean zither, and it is most of what makes
the instrument sound like itself; notes cut out of a recording and laid one by one have none of it. `bent`
below names every number.

With "beat": {"frames": 14, "first": 0} in the edit list, the film has a beat: one every 14 frames, the first
on frame 0. An "at" or "span" layer may then name its places in beats, "beats": [0, 2, 3.5], and not in frames;
parts of a beat are places too. When the cuts of the film are on the same beats, strokes and cuts fall together
(tools/beat.py reads both). A score may carry a "beat" of its own, which then counts.

Two layers are made in code and have no source:

    {"kind": "tone", "hz": [41.2, 82.4], "points": [[0, -40], [16, -12], [20, -50]], "beat": 0.3}
        a held low tone under the whole film. "points" are (seconds, level in dB); the level goes in straight
        lines from one to the next. "beat" sets the right side that many hertz higher, so the tone slowly sways.
    {"kind": "rush", "to_frame": 399, "length": 1.6, "band": [500, 7000], "gain": 0.25}
        a rush of noise that grows over `length` seconds and stops on the named frame.

Two more kinds are made in code, the sounds of a drum machine, for a modern beat under the old instruments:

    {"kind": "drum", "voice": "kick", "beats": [8, 8.75, 10, 10.5], "gain": 0.9, "dry": true}
        one stroke on each named beat (or frame). Voices: "kick" (a low sine that falls in pitch), "clap",
        "snare", "hat" (a short tick of high noise) and "open_hat" (a longer one). "gain" is one number for all
        strokes or a list with one per stroke.
    {"kind": "bass", "beats": [8, 10], "hz": [82.4, 69.3], "lengths": [1.5, 1.5], "gain": 0.5, "dry": true}
        low synthesizer notes: where each starts, its pitch, and how many beats it lasts. The sine is pushed
        until it flattens, so that loudspeakers too small for the low tone still give its overtones.

Any layer may be "dry": it is then left out of the room below, as low drums and bass usually are.

"room" adds the ring of a room to the whole mix ({"seconds": 1.6, "wet": 0.15}), so that notes cut out of a
recording do not stop dead. "peak_db" is the peak the finished mix is brought to; the loudness of the film is set
afterwards, on the film. "fade_out" fades the last seconds of the mix to silence.
"""
import argparse
import json
import pathlib
import subprocess

import numpy as np

HOP = 0.005            # seconds between two readings of the level
ATTACK = 0.004         # fade at the start of a cut-out note, seconds
RELEASE = 0.06         # fade at its end


def envelope(mono, rate):
    hop = max(1, int(HOP * rate))
    n = len(mono) // hop
    if n == 0:
        return np.zeros(0)
    return np.sqrt((mono[:n * hop].astype(np.float64).reshape(n, hop) ** 2).mean(axis=1))


def onsets(mono, rate, min_gap=0.12, rise=0.18):
    """Sample positions where a stroke starts.

    A stroke is a sudden gain of sound across the spectrum, so a note that only wavers while it rings does not
    count. Each reading compares the spectrum of 21 ms with the one 5 ms before; a stroke is a peak of that gain
    of at least `rise` of the largest one, and the strongest within `min_gap` seconds. The start is then set to
    the millisecond where the level climbs fastest.
    """
    mono = np.asarray(mono, np.float64)
    if len(mono) < 64 or np.abs(mono).max() < 1e-4:
        return []
    hop, n = max(1, int(HOP * rate)), 1 << int(np.ceil(np.log2(0.021 * rate)))
    padded = np.concatenate([np.zeros(n), mono, np.zeros(n)])
    count = 1 + (len(padded) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(count)[:, None]
    spec = np.abs(np.fft.rfft(padded[idx] * np.hanning(n), axis=1))
    comp = np.log1p(spec * (200.0 / spec.max()))
    flux = np.maximum(0.0, np.diff(comp, axis=0)).sum(axis=1)
    w, top = max(1, int(min_gap / HOP)), flux.max()
    if top <= 0:
        return []
    ms = max(1, rate // 1000)
    found = []
    for i in np.flatnonzero(flux >= rise * top):
        if flux[i] < flux[max(0, i - w):i + w + 1].max():
            continue
        guess = (i + 1) * hop - n // 2                           # where the middle of the later reading falls
        a, b = max(0, guess - 40 * ms), min(len(mono), guess + 25 * ms)
        fine = np.sqrt((mono[a:a + (b - a) // ms * ms].reshape(-1, ms) ** 2).mean(axis=1))
        if len(fine) < 5:
            continue
        climb = fine[3:] - fine[:-3]
        start = max(0, a + int(np.argmax(climb)) * ms - ms // 2)
        if not found or start - found[-1] >= min_gap * rate:
            found.append(start)
    return found


def slice_notes(audio, rate, starts, max_len=2.0):
    """Each stroke as a note of its own: from its start to the next stroke or `max_len` seconds, faded at both ends."""
    notes = []
    for k, s in enumerate(starts):
        end = min(len(audio), s + int(max_len * rate), starts[k + 1] if k + 1 < len(starts) else len(audio))
        note = np.array(audio[s:end], np.float32)
        if len(note) < 8:
            continue
        a, r = min(len(note) // 2, int(ATTACK * rate)), min(len(note) // 2, int(RELEASE * rate))
        shape = np.ones(len(note), np.float32)
        shape[:a] = np.linspace(0, 1, a, endpoint=False)
        shape[len(note) - r:] = np.linspace(1, 0, r)
        notes.append(note * (shape if note.ndim == 1 else shape[:, None]))
    return notes


def mono(audio):
    return audio if audio.ndim == 1 else audio.mean(axis=1)


def pitch(note, rate, low=55.0, high=1600.0):
    """The pitch of a note in hertz, from the part just after its attack; 0 if it has none."""
    x = mono(np.asarray(note, np.float64))[int(0.01 * rate):int(0.26 * rate)]
    if len(x) < int(rate / low) * 2:
        return 0.0
    x = x - x.mean()
    spec = np.fft.rfft(x, 2 * len(x))
    ac = np.fft.irfft(spec * np.conj(spec))[:len(x)]
    if ac[0] <= 0:
        return 0.0
    ac = ac / (ac[0] * (1 - np.arange(len(x)) / len(x)))          # even out the shrinking overlap
    lo, hi = int(rate / high), min(len(x) // 2, int(rate / low))
    seg = ac[lo:hi]
    if len(seg) < 3 or seg.max() < 0.3:
        return 0.0
    k = int(np.flatnonzero(seg >= 0.92 * seg.max())[0])
    while k + 1 < len(seg) and seg[k + 1] > seg[k]:
        k += 1
    lag = lo + k
    if 0 < k < len(seg) - 1:
        y0, y1, y2 = seg[k - 1], seg[k], seg[k + 1]
        if y0 - 2 * y1 + y2 != 0:
            lag += 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2)
    return float(rate / lag)


def by_pitch(notes, rate):
    return sorted(notes, key=lambda n: pitch(n, rate))


def cut_frames(cut):
    out, at = [], 0
    for s in cut["shots"]:
        out.append(at)
        at += s["frames"]
    return out


def frame_time(cut, frame):
    return frame / cut["fps"]


def lay(mix, note, time, rate, gain=1.0, pan=0.0):
    """Add a note to the mix so that its first sample falls on `time` seconds. `pan`: -1 left, 0 middle, 1 right."""
    start = int(round(time * rate))
    n = min(len(note), len(mix) - start)
    if n <= 0 or start < 0:
        return
    sides = (gain * min(1.0, 1.0 - pan), gain * min(1.0, 1.0 + pan))
    for ch in (0, 1):
        src = note[:n] if note.ndim == 1 else note[:n, ch]
        mix[start:start + n, ch] += src * sides[ch]


def ramp(n, lo, hi):
    return [hi] if n <= 1 else [lo + (hi - lo) * k / (n - 1) for k in range(n)]


def to_peak(mix, db):
    top = float(np.abs(mix).max())
    return mix if top == 0 else (mix * (10 ** (db / 20) / top)).astype(np.float32)


def retune(audio, semitones):
    """The same sound higher or lower by `semitones`, the way a tape does it: faster is higher and shorter."""
    if not semitones:
        return audio
    step = 2 ** (semitones / 12)
    at = np.arange(0, len(audio) - 1, step)
    if audio.ndim == 1:
        return np.interp(at, np.arange(len(audio)), audio).astype(np.float32)
    return np.stack([np.interp(at, np.arange(len(audio)), audio[:, ch]) for ch in range(audio.shape[1])], axis=1).astype(np.float32)


def bent(note, rate, way):
    """A note whose pitch moves after it is struck, the way a zither player's left hand presses the string
    beyond the bridge. `way` may name a fall and a shake:

        {"fall": 1, "hold": 0.08, "over": 0.09}                 the note starts as recorded, is held for `hold`
                                                                seconds and falls by `fall` semitones over `over`
                                                                seconds: a string struck while pressed, then let go
        {"from": 1, "hold": 0.08, "over": 0.09}                 the same fall, counted the other way: the note
                                                                starts `from` semitones above the recording and
                                                                comes down to it (the "broken" tone of the mode)
        {"shake": 0.8, "hz": 5, "after": 0.12, "grow": 0.3}     from `after` seconds on the pitch sways upward by
                                                                `shake` semitones and back, `hz` times a second;
                                                                the sway reaches its full width over `grow` seconds

    The recording is read faster or slower as it goes, so a lower stretch also lasts longer."""
    if not way:
        return note
    note = np.asarray(note, np.float32)
    t = np.arange(int(len(note) * 2 ** (max(0.0, way.get("fall", 0.0)) / 12)) + 1) / rate
    up = np.zeros(len(t))                                              # semitones above the recorded pitch
    if way.get("fall") or way.get("from"):
        x = np.clip((t - way.get("hold", 0.08)) / max(way.get("over", 0.09), 1e-6), 0, 1)
        x = x * x * (3 - 2 * x)
        up += way.get("from", 0.0) * (1 - x) - way.get("fall", 0.0) * x
    if way.get("shake"):
        since = t - way.get("after", 0.12)
        width = np.clip(since / way["grow"], 0, 1) if way.get("grow", 0.3) > 0 else (since >= 0).astype(float)
        up += way["shake"] * width * (1 - np.cos(2 * np.pi * way.get("hz", 5.0) * np.clip(since, 0, None))) / 2
    step = 2 ** (up / 12)
    at = np.concatenate([[0.0], np.cumsum(step)[:-1]])                 # where each new sample is read
    at = at[at <= len(note) - 1]
    was = np.arange(len(note))
    if note.ndim == 1:
        return np.interp(at, was, note).astype(np.float32)
    return np.stack([np.interp(at, was, note[:, ch]) for ch in range(note.shape[1])], axis=1).astype(np.float32)


def even_out(notes):
    return [n / max(1e-9, float(np.abs(n).max())) for n in notes]


def room(mix, rate, seconds=1.6, wet=0.15, seed=7):
    """Add the ring of a room: the mix played into a burst of noise that dies away over `seconds`."""
    if not wet:
        return mix
    n = int(seconds * rate)
    rng = np.random.default_rng(seed)
    t = np.arange(n) / rate
    out = np.array(mix, np.float32)
    size = 1 << int(np.ceil(np.log2(len(mix) + n)))
    for ch in range(mix.shape[1]):
        ir = rng.standard_normal(n) * np.exp(-6.9 * t / seconds)           # 60 dB down at the end
        ir[:int(0.012 * rate)] = 0                                           # the room answers a moment later
        ir = np.convolve(ir, np.ones(24) / 24, mode="same")                 # a soft room, not a bright one
        ir /= np.sqrt((ir ** 2).sum())
        tail = np.fft.irfft(np.fft.rfft(mix[:, ch], size) * np.fft.rfft(ir, size), size)[:len(mix)]
        out[:, ch] += (wet * tail).astype(np.float32)
    return out


def shelf(audio, rate, db, corner=2500.0):
    """The same sound with everything above `corner` hertz raised by `db`; the step is an octave wide."""
    if not db:
        return audio
    spec = np.fft.rfft(audio, axis=0)
    freq = np.fft.rfftfreq(len(audio), 1 / rate)
    lift = 10 ** (db / 20 * np.clip(np.log2(np.maximum(freq, 1e-9) / corner) + 0.5, 0, 1))
    spec = spec * (lift if audio.ndim == 1 else lift[:, None])
    return np.fft.irfft(spec, len(audio), axis=0).astype(np.float32)


def tone(n, rate, hz, points, beat=0.0):
    """A held tone of `n` samples: the named pitches together, its level following `points` (seconds, dB)."""
    t = np.arange(n) / rate
    level = 10 ** (np.interp(t, [p[0] for p in points], [p[1] for p in points]) / 20)
    sides = [sum(np.sin(2 * np.pi * (f + shift) * t) for f in hz) / len(hz) for shift in (0.0, beat)]
    return np.stack([side * level for side in sides], axis=1).astype(np.float32)


def rush(n, rate, band, seed=3):
    """Noise between the two frequencies of `band` that grows from nothing over `n` samples and then stops."""
    rng = np.random.default_rng(seed)
    freq = np.fft.rfftfreq(n, 1 / rate)
    keep = (freq >= band[0]) & (freq <= band[1])
    grow = np.linspace(0, 1, n) ** 2.5
    stop = min(n, int(0.008 * rate))
    grow[n - stop:] *= np.linspace(1, 0, stop)
    sides = []
    for _ in range(2):
        noise = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * keep, n)
        sides.append(noise / max(1e-9, float(np.abs(noise).max())) * grow)
    return np.stack(sides, axis=1).astype(np.float32)


def _two(x):
    return np.stack([x, x], axis=1).astype(np.float32) / max(float(np.abs(x).max()), 1e-9)


def _band(noise, rate, low, high):
    spectrum = np.fft.rfft(noise)
    freq = np.fft.rfftfreq(len(noise), 1 / rate)
    spectrum[(freq < low) | (freq > high)] = 0
    return np.fft.irfft(spectrum, len(noise))


def drum(voice, rate, seed=5):
    """One stroke of a drum machine, made in code and brought to full level."""
    noise = np.random.default_rng(seed).standard_normal
    if voice == "kick":
        t = np.arange(int(0.5 * rate)) / rate
        hz = 46 + 110 * np.exp(-t / 0.035)                              # the pitch falls from 156 to 46 hertz
        x = np.sin(2 * np.pi * np.cumsum(hz) / rate) * np.exp(-t / 0.16)
        x[:int(0.002 * rate)] *= np.linspace(0, 1, int(0.002 * rate))
    elif voice in ("hat", "open_hat"):
        ring = 0.03 if voice == "hat" else 0.16
        t = np.arange(int(6 * ring * rate)) / rate
        x = _band(noise(len(t)), rate, 7000, 16000) * np.exp(-t / ring)
    elif voice == "clap":
        t = np.arange(int(0.35 * rate)) / rate
        level = np.zeros(len(t))
        for k, start in enumerate((0.0, 0.011, 0.022, 0.033)):          # four hands, a hundredth of a second apart
            level += (t >= start) * np.exp(-np.maximum(t - start, 0) / (0.09 if k == 3 else 0.012))
        x = _band(noise(len(t)), rate, 900, 6000) * level
    elif voice == "snare":
        t = np.arange(int(0.3 * rate)) / rate
        x = _band(noise(len(t)), rate, 1500, 10000) * np.exp(-t / 0.07) + 0.6 * np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05)
    else:
        raise SystemExit(f"no drum voice called {voice}")
    return _two(x)


def bass(rate, hz, seconds):
    """A low synthesizer note at full level: a sine pushed until it flattens, which gives it overtones."""
    n = int(seconds * rate)
    x = np.tanh(4.0 * np.sin(2 * np.pi * hz * np.arange(n) / rate))
    start, end = int(0.008 * rate), min(n // 2, int(0.05 * rate))
    x[:start] *= np.linspace(0, 1, start)
    x[n - end:] *= np.linspace(1, 0, end)
    return _two(x)


def gains(layer, count):
    """The level of each stroke of a layer: its "gain" as one number for all, or as a list with one each."""
    g = layer.get("gain", 1.0)
    return [g] * count if isinstance(g, (int, float)) else list(g)


def load(path, rate):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(rate), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def faded(part, rate, fade):
    part = np.array(part, np.float32)
    fin, fout = (min(len(part), int(f * rate)) for f in fade)
    if fin:
        part[:fin] *= np.linspace(0, 1, fin)[:, None]
    if fout:
        part[len(part) - fout:] *= np.linspace(1, 0, fout)[:, None]
    return part


def places(beat, layer):
    """The frames a layer plays on: its "frames", or its "beats" turned into frames by the beat of the film."""
    if "beats" not in layer:
        return layer["frames"]
    if not beat:
        raise SystemExit("a layer names beats, and neither the edit list nor the score has a \"beat\"")
    return [beat.get("first", 0) + b * beat["frames"] for b in layer["beats"]]


def build(cut, score, read):
    """The whole mix. `read(name)` gives a recording as stereo samples at the rate of the score."""
    rate = score.get("rate", 48000)
    total = sum(s["frames"] for s in cut["shots"])
    wet = np.zeros((int(round(total / cut["fps"] * rate)), 2), np.float32)
    dry = np.zeros_like(wet)
    firsts = cut_frames(cut)
    beat = score.get("beat") or cut.get("beat")
    for layer in score["layers"]:
        mix = dry if layer.get("dry") else wet
        if layer["kind"] == "drum":
            stroke = drum(layer["voice"], rate, layer.get("seed", 5))
            frames = places(beat, layer)
            for frame, gain in zip(frames, gains(layer, len(frames))):
                lay(mix, stroke, frame_time(cut, frame), rate, gain, layer.get("pan", 0.0))
            continue
        if layer["kind"] == "bass":
            frames = places(beat, layer)
            for frame, hz, length, gain in zip(frames, layer["hz"], layer["lengths"], gains(layer, len(frames))):
                lay(mix, bass(rate, hz, length * beat["frames"] / cut["fps"]), frame_time(cut, frame), rate, gain)
            continue
        if layer["kind"] == "tone":
            mix += tone(len(mix), rate, layer["hz"], layer["points"], layer.get("beat", 0.0))
            continue
        if layer["kind"] == "rush":
            n = int(layer["length"] * rate)
            lay(mix, rush(n, rate, layer.get("band", [500, 7000])), frame_time(cut, layer["to_frame"]) - n / rate,
                rate, layer.get("gain", 0.25))
            continue
        audio = shelf(retune(read(layer["source"]), layer.get("tune", 0)), rate, layer.get("bright", 0),
                      layer.get("bright_from", 2500.0))
        tuned = 2 ** (layer.get("tune", 0) / 12)                       # a tuned recording runs faster or slower
        if layer["kind"] == "span":
            a = int(layer["start"] / tuned * rate)
            part = faded(audio[a:a + int(layer["length"] / tuned * rate)], rate, layer.get("fade", [0.004, 0.06]))
            frames = places(beat, layer)
            for frame, gain in zip(frames, gains(layer, len(frames))):
                lay(mix, part, frame_time(cut, frame), rate, gain)
            continue
        notes = even_out(slice_notes(audio, rate, onsets(mono(audio), rate), layer.get("max_len", 2.0)))
        if not notes:
            raise SystemExit(f"no strokes found in {layer['source']}")
        if layer.get("order") == "pitch":
            notes = by_pitch(notes, rate)
        if layer["kind"] == "cuts":
            first, last = layer["shots"]
            frames = [firsts[k] for k in range(first, last + 1) if k not in layer.get("skip", [])]
            levels = ramp(len(frames), *layer.get("gain", [1.0, 1.0]))
        else:
            frames = places(beat, layer)
            levels = gains(layer, len(frames))
        names = layer.get("notes") or list(range(len(notes)))
        bends = layer.get("bends") or [None]
        for k, (frame, gain) in enumerate(zip(frames, levels)):
            pan = layer.get("pan", 0.0) * (1 if k % 2 else -1)
            lay(mix, bent(notes[names[k % len(names)]], rate, bends[k % len(bends)]), frame_time(cut, frame), rate,
                gain, pan)
    r = score.get("room", {})
    mix = room(wet, rate, r.get("seconds", 1.6), r.get("wet", 0.15)) + dry
    mix = to_peak(mix, score.get("peak_db", -1.0))
    n = min(len(mix), int(score.get("fade_out", 0) * rate))
    if n:
        mix[len(mix) - n:] *= np.linspace(1, 0, n, dtype=np.float32)[:, None]
    return mix


def write(path, mix, rate):
    path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(["ffmpeg", "-v", "error", "-n", "-f", "f32le", "-ar", str(rate), "-ac", "2", "-i", "-",
                           "-c:a", "pcm_s24le", str(path)], input=mix.astype(np.float32).tobytes())
    if proc.returncode:
        raise SystemExit("ffmpeg failed")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cut", nargs="?", type=pathlib.Path)
    ap.add_argument("score", nargs="?", type=pathlib.Path)
    ap.add_argument("--raw", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path)
    ap.add_argument("--strokes", type=pathlib.Path, help="list the strokes found in one recording")
    ap.add_argument("--max-len", type=float, default=2.0)
    args = ap.parse_args(argv)
    if args.strokes:
        rate = 48000
        audio = load(args.strokes, rate)
        starts = onsets(mono(audio), rate)
        notes = slice_notes(audio, rate, starts, args.max_len)
        print(f"{args.strokes.name}: {len(audio) / rate:.1f} s, {len(starts)} strokes")
        for k, (s, n) in enumerate(zip(starts, notes)):
            level = 20 * np.log10(max(1e-6, float(np.abs(n).max())))
            print(f"  {k:3d}  at {s / rate:6.2f} s  rings {len(n) / rate:4.2f} s  {pitch(n, rate):7.1f} Hz  peak {level:5.1f} dB")
        return
    if args.out.exists():
        raise SystemExit(f"{args.out} exists; choose a new name")
    cut = json.loads(args.cut.read_text(encoding="utf-8"))
    score = json.loads(args.score.read_text(encoding="utf-8"))
    rate = score.get("rate", 48000)
    mix = build(cut, score, lambda name: load(args.raw / name, rate))
    write(args.out, mix, rate)
    print(f"{args.out}: {len(mix) / rate:.2f} s")


if __name__ == "__main__":
    main()
