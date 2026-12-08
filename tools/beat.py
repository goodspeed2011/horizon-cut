"""Does the film keep time? Where its cuts fall on the beat, and whether the sound strikes on it.

    python tools/beat.py edits/cut-v5.json                            # every cut, counted in beats
    python tools/beat.py edits/cut-v5.json --sound renders/cut-v5.mp4 # and what the sound does on the beats
    python tools/beat.py edits/cut-v4.json --find                     # the beat that fits a list of cuts best

An edit list may name the beat of the film: "beat": {"frames": 14, "first": 0} is one beat every 14 frames, the
first on frame 0. A film keeps time when its cuts are on beats or half beats and the sound strikes there too: the
eye and the ear then get the same pulse. Cuts that only carry a stroke each do not make a pulse, because the
strokes come as unevenly as the cuts do.

Three readings, all printed:

- the cuts: how many are on a beat, how many on a half beat, and which are on neither;
- with --sound, the strokes: on how many beats and half beats the sound strikes, and of all the strokes found
  in the sound, how many are within 30 ms of a beat, a half beat or a quarter. If strokes fell anywhere, the
  share on a beat or half beat would be the share of the time that lies so near one; that number is printed too;
- with --find, no beat is taken from the edit list: every beat from 8 to 20 frames is tried, and the one that
  puts most cuts on a beat or half beat is named, with the share to expect from cuts that fall anywhere.

Nothing is written. The sound is read with ffmpeg, from a film or a sound file.
"""
import argparse
import json
import pathlib
import subprocess

import numpy as np

RATE = 22050
NEAR = 0.03          # seconds: a stroke this near a line is on it


def cuts(cut):
    """The first frame of every shot but the first."""
    out, frame = [], 0
    for shot in cut["shots"][:-1]:
        frame += shot["frames"]
        out.append(frame)
    return out


def in_beats(frame, beat):
    return (frame - beat.get("first", 0)) / beat["frames"]


def sort_cuts(frames, beat):
    """(on a beat, on a half beat, elsewhere): three lists of frames."""
    on, half, off = [], [], []
    for frame in frames:
        b = in_beats(frame, beat)
        (on if abs(b - round(b)) < 1e-6 else half if abs(2 * b - round(2 * b)) < 1e-6 else off).append(frame)
    return on, half, off


def find(frames, low=8.0, high=20.0):
    """The beat that puts most of the frames on a beat or half beat, a frame counting as on a line when the line
    is less than half a frame away. Returns (frames per beat, first frame, share on a line, share by chance).
    Lines closer together catch more frames by chance, so beats are compared by what they catch beyond that."""
    frames = np.asarray(frames, np.float64)
    best, best_key = None, None
    for per in np.arange(low, high + 1e-6, 0.25):
        gap = per / 2
        for first in np.arange(0, gap, 0.25):
            away = np.abs((frames - first + gap / 2) % gap - gap / 2)
            share = float((away < 0.5).mean())
            chance = min(1.0, 1 / gap)
            key = (round(share - chance, 6), -float(away.mean()))      # of equal beats, the one nearest the cuts
            if best is None or key > best_key:
                best, best_key = (float(per), float(first), share, chance), key
    return best


def read(path, rate=RATE):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-vn", "-ac", "1", "-ar", str(rate),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def rises(mono, rate=RATE, size=512, hop=128):
    """How much the sound rises at each moment: (times, curve). The spectrum is read every `hop` samples and all
    that grew since the reading before is summed, so a stroke is a peak and a held note is nothing."""
    count = 1 + (len(mono) - size) // hop
    at = np.arange(size)[None, :] + hop * np.arange(count)[:, None]
    spectrum = np.log1p(30 * np.abs(np.fft.rfft(mono[at] * np.hanning(size), axis=1)))
    curve = np.maximum(spectrum[1:] - spectrum[:-1], 0).sum(axis=1)
    return (np.arange(1, count) * hop + size / 2) / rate, curve


def strokes(times, curve, level=0.15, apart=0.06):
    """The moments of the strokes: the peaks of the curve that come up to `level` of what the strong strokes of
    this sound reach (the top hundredth of the curve), the highest of any that are less than `apart` seconds
    from each other."""
    strong = np.percentile(curve, 99)
    span = max(1, int(round(apart / (times[1] - times[0]))))
    out = []
    for k in np.flatnonzero(curve >= level * strong):
        if curve[k] == curve[max(0, k - span):k + span + 1].max() and (not out or times[k] - out[-1] >= apart):
            out.append(float(times[k]))
    return out


def sort_strokes(moments, beat_seconds, first=0.0, near=NEAR):
    """How many strokes are on a beat, on a half beat, on a quarter, and elsewhere: four counts."""
    counts = [0, 0, 0, 0]
    for m in moments:
        for k, part in enumerate((1, 2, 4)):
            gap = beat_seconds / part
            if abs((m - first + gap / 2) % gap - gap / 2) <= near:
                counts[k] += 1
                break
        else:
            counts[3] += 1
    return counts


def struck(found, moments, near=0.04):
    """For each moment, whether one of the strokes found is within `near` seconds of it."""
    found = np.asarray(found)
    return [bool(len(found) and np.min(np.abs(found - m)) <= near) for m in moments]


def report(cut, sound=None):
    beat, fps = cut["beat"], cut["fps"]
    total = sum(s["frames"] for s in cut["shots"])
    seconds = beat["frames"] / fps
    print(f"beat: {beat['frames']} frames = {seconds:.2f} s, {60 / seconds:.0f} a minute, the first on frame "
          f"{beat.get('first', 0)}; the film is {in_beats(total, beat):g} beats long")
    frames = cuts(cut)
    on, half, off = sort_cuts(frames, beat)
    print(f"cuts: {len(frames)}. On a beat {len(on)}, on a half beat {len(half)}, elsewhere {len(off)}"
          + (": " + ", ".join(f"frame {f} (beat {in_beats(f, beat):.2f})" for f in off) if off else ""))
    if sound is None:
        return
    end = frames[-1] / fps                                   # the pulse is read up to the last cut
    found = [m for m in strokes(*rises(read(sound))) if m < end + NEAR]
    first = beat.get("first", 0) / fps
    count = int(np.floor((end - first) / seconds + 1e-6)) + 1
    beats = [first + k * seconds for k in range(count)]
    halves = [b + seconds / 2 for b in beats if b + seconds / 2 < end]
    on, half, quarter, off = sort_strokes(found, seconds, first)
    print(f"sound, up to the last cut ({end:.2f} s):")
    print(f"  a stroke on {sum(struck(found, beats))} of {len(beats)} beats and on "
          f"{sum(struck(found, halves))} of {len(halves)} half beats")
    print(f"  {len(found)} strokes: {on} on a beat, {half} on a half beat, {quarter} on a quarter, {off} elsewhere; "
          f"{100 * (on + half) / max(1, len(found)):.0f} % on a beat or half beat "
          f"({100 * min(1.0, 4 * NEAR / seconds):.0f} % if strokes fell anywhere)")
    print(f"  a stroke on {sum(struck(found, [f / fps for f in frames]))} of {len(frames)} cuts")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cut", type=pathlib.Path)
    ap.add_argument("--sound", type=pathlib.Path, help="a film or a sound file to read the strokes from")
    ap.add_argument("--find", action="store_true", help="name the beat that fits the cuts best")
    args = ap.parse_args(argv)
    cut = json.loads(args.cut.read_text(encoding="utf-8"))
    if args.find:
        per, first, share, chance = find(cuts(cut))
        print(f"best beat: {per:g} frames, the first on frame {first:g}: {100 * share:.0f} % of the cuts are on a beat "
              f"or half beat ({100 * chance:.0f} % for cuts that fall anywhere)")
        return
    if "beat" not in cut:
        raise SystemExit("the edit list names no \"beat\"; --find names the one that fits its cuts best")
    report(cut, args.sound)


if __name__ == "__main__":
    main()
