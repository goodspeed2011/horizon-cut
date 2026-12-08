"""Where the beats of a piece of music fall: its tempo, its first beat, and what each beat holds.

    python tools/pulse.py media/sound-raw/piece.mp3 --near 94 --to 0.64

A film cut to a beat can take a piece of music played at about that tempo, when the bars of the piece are laid
on the beats of the film: one "span" layer of tools/sound.py for each stretch of bars, tuned by the few cents
that make a beat of the piece as long as a beat of the film. For that the beats of the piece have to be known
to a few thousandths of a second. This tool reads them:

- the tempo: of all tempos within a tenth of the one named with --near, the one whose beats fall on most of the
  strokes of the piece; then set finer on the strokes themselves, by a straight line through those on beats;
- how steady the piece is: how far its strokes lie from that line. A piece that drifts cannot be laid in one
  stretch, only bar by bar;
- with --to (the seconds of one beat of the film), the semitones to tune the piece by;
- a table of the beats: when each falls, how much low sound it holds (under 150 Hz: kick and bass), how much
  high sound (over 6 kHz: hats and small gongs), how much in all, and how hard the low sound strikes on it
  (the low sound of the 80 ms after the beat beyond that of the 80 ms before).
  The bars are taken to begin where the low strokes are hardest, and the full piece to begin on the first beat
  whose low sound is well above that of the quietest beats.

Nothing is written. The sound is read with ffmpeg.
"""
import argparse
import pathlib

import numpy as np

import beat as bt

LOW, HIGH = 150.0, 6000.0      # Hz: under the first is "low", over the second is "high"


def tempo(times, curve, near, within=0.1, step=0.0002):
    """(seconds per beat, the first beat in seconds, the share of beats with a stroke on them).

    `times`, `curve` are how much the sound rises at each moment (beat.rises)."""
    dt = float(times[1] - times[0])
    smooth = np.convolve(curve, [0.25, 0.5, 1.0, 0.5, 0.25], mode="same")
    end = float(times[-1])
    best = None
    for period in np.arange(60 / (near * (1 + within)), 60 / (near * (1 - within)) + 1e-9, step):
        phases = np.arange(0.0, period, dt)
        count = int((end - period) / period)
        at = phases[:, None] + period * np.arange(count)[None, :]
        score = smooth[np.clip(np.round((at - times[0]) / dt).astype(int), 0, len(smooth) - 1)].mean(axis=1)
        k = int(np.argmax(score))
        if best is None or score[k] > best[0]:
            best = (float(score[k]), float(period), float(phases[k]))
    _, period, first = best
    found = np.asarray(bt.strokes(times, curve))
    for _ in range(3):                                               # set finer on the strokes themselves
        index = np.round((found - first) / period)
        on = np.abs(found - (first + index * period)) < 0.04
        if on.sum() < 8:
            break
        period, first = (float(x) for x in np.polyfit(index[on], found[on], 1))
    first -= period * np.floor((first - float(times[0])) / period)   # counted back to the start of the piece
    if first > period - 0.02:
        first -= period
    beats = np.arange(first, end, period)
    share = float(np.mean([np.min(np.abs(found - b)) < 0.04 for b in beats])) if len(found) else 0.0
    return period, first, share


def off_the_line(found, period, first, near=0.04):
    """For every stroke that lies on a beat, how far from the beat it is, in seconds (later is positive)."""
    found = np.asarray(found)
    away = found - (first + np.round((found - first) / period) * period)
    return away[np.abs(away) < near]


def tune(period, to):
    """The semitones to tune a piece by, so that its beat of `period` seconds becomes one of `to` seconds."""
    return float(12 * np.log2(period / to))


def band(mono, rate, low, high):
    spectrum = np.fft.rfft(mono)
    hz = np.fft.rfftfreq(len(mono), 1 / rate)
    spectrum[(hz < low) | (hz >= high)] = 0
    return np.fft.irfft(spectrum, len(mono))


def db(x):
    return float(10 * np.log10(np.mean(np.square(x)) + 1e-12)) if len(x) else -120.0


def table(mono, rate, period, first):
    """One row for each whole beat of the piece: {"at", "low", "high", "all", "low_stroke"}, levels in dB.
    "low_stroke" is the low sound that the 80 ms after the beat hold beyond the 80 ms before it (-120: none).
    It is a level and not a ratio: a filter rings ahead of a hard stroke by an amount that grows with the
    stroke, so the ratio of after to before comes out the same for a hard stroke and a light one."""
    low, high = band(mono, rate, 0, LOW), band(mono, rate, HIGH, rate)
    rows, k = [], 0
    edge = int(0.08 * rate)
    while first + (k + 1) * period <= len(mono) / rate:
        a, b = (max(0, int(round((first + (k + x) * period) * rate))) for x in (0, 1))
        rows.append({"at": first + k * period, "low": db(low[a:b]), "high": db(high[a:b]), "all": db(mono[a:b]),
                     "low_stroke": float(10 * np.log10(max(1e-12, np.mean(np.square(low[a:a + edge]))
                                                           - (np.mean(np.square(low[max(0, a - edge):a])) if a else 0))))})
        k += 1
    return rows


def bar(low_strokes, beats=4):
    """Which beat of every `beats` is the first of the bar: the one on which the low sound strikes hardest."""
    strokes = 10 ** (np.asarray(low_strokes, float) / 10)
    return int(np.argmax([strokes[k::beats].mean() if len(strokes[k::beats]) else 0 for k in range(beats)]))


def entry(rows, above=15.0):
    """The first beat on which the full piece plays: its low sound is `above` dB over that of the quietest fifth
    of the beats, and stays so on the beat after. None if the low sound never comes in."""
    low = np.array([r["low"] for r in rows])
    floor = np.percentile(low, 20)
    for k in range(len(low) - 1):
        if low[k] > floor + above and low[k + 1] > floor + above - 6:
            return k
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("sound", type=pathlib.Path)
    ap.add_argument("--near", type=float, required=True, help="the tempo to look near, in beats a minute")
    ap.add_argument("--to", type=float, help="the seconds of one beat of the film")
    args = ap.parse_args(argv)
    mono = bt.read(args.sound)
    times, curve = bt.rises(mono)
    period, first, share = tempo(times, curve, args.near)
    off = off_the_line(bt.strokes(times, curve), period, first)
    print(f"{args.sound.name}: {len(mono) / bt.RATE:.2f} s; a beat is {period:.4f} s ({60 / period:.2f} a minute), "
          f"the first at {first:.3f} s; a stroke on {100 * share:.0f} % of the beats")
    if len(off):
        print(f"strokes on beats: {len(off)}, off the line by {1000 * np.sqrt(np.mean(off ** 2)):.1f} ms (root mean "
              f"square), at most {1000 * np.abs(off).max():.1f} ms")
    if args.to:
        print(f"tune by {tune(period, args.to):+.3f} semitones for a beat of {args.to:g} s")
    rows = table(mono, bt.RATE, period, first)
    one, start = bar([r["low_stroke"] for r in rows]), entry(rows)
    print(f"bars begin on beats {one}, {one + 4}, {one + 8} ...; the full piece begins on beat "
          f"{'none' if start is None else start}")
    print("beat    at s   low dB  high dB   all dB  low stroke")
    for k, r in enumerate(rows):
        print(f"{k:4d} {r['at']:7.3f} {r['low']:8.1f} {r['high']:8.1f} {r['all']:8.1f} {r['low_stroke']:9.1f}"
              + ("  |" if (k - one) % 4 == 0 else ""))


if __name__ == "__main__":
    main()
