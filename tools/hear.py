"""What a piece plays, read from its spectrum: the strongest tone of every half beat, and the key it fits.

    python tools/hear.py PIECE PERIOD FIRST FROM_BEAT TO_BEAT
    python tools/hear.py media/sound-raw/piece.mp3 0.6521 0.080 0 16

In: a sound file (anything ffmpeg reads), the seconds of one beat (PERIOD) and of the first beat (FIRST), as
tools/pulse.py prints them, and the beats to read, FROM_BEAT included, TO_BEAT not.

Out: printed only, nothing is written. For every half beat the pitch class (C, C#, ... B) with the most energy
between 70 and 2000 Hz ("." where the half beat is quieter than -45 dBFS), four bars of four beats to a line;
then the pitch classes by weight over the whole stretch and the major or minor key whose profile fits the
weights best (correlation with the Krumhansl key profiles).
"""
import argparse

import numpy as np

import beat as bt

NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
QUIET_DB = -45.0


def chroma(seg, rate, low=70.0, high=2000.0):
    """(energy per pitch class, frequency of the strongest peak, its distance from the tempered pitch in semitones)."""
    n = 1 << int(np.ceil(np.log2(max(len(seg), 8192) * 2)))
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n)) ** 2
    hz = np.fft.rfftfreq(n, 1 / rate)
    keep = (hz >= low) & (hz < high)
    midi = 69 + 12 * np.log2(hz[keep] / 440.0)
    out = np.zeros(12)
    np.add.at(out, np.round(midi).astype(int) % 12, sp[keep])
    k = int(np.argmax(sp * keep))
    peak = midi[np.argmax(sp[keep])]
    return out, float(hz[k]), float(peak - round(peak))


def key(total):
    """(fit, name) of the major or minor key whose profile correlates best with the twelve weights."""
    return max((np.corrcoef(np.roll(prof, k), total)[0, 1], NAMES[k] + mode) for k in range(12)
               for prof, mode in ((MAJOR, " major"), (MINOR, " minor")))


def tones(mono, rate, period, first, a, b):
    """(one name per half beat from beat a to beat b, weights of the twelve pitch classes over the stretch)."""
    line, total = [], np.zeros(12)
    for h in range(2 * a, 2 * b):
        t0 = first + h * period / 2
        seg = mono[max(0, int(t0 * rate)):int((t0 + period / 2) * rate)]
        if len(seg) < 100:
            break
        c, _, _ = chroma(seg, rate)
        total += c / (c.sum() + 1e-12)
        level = 10 * np.log10(np.mean(seg ** 2) + 1e-12)
        line.append(NAMES[int(np.argmax(c))] if level > QUIET_DB else ".")
    return line, total


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("piece", help="sound file")
    ap.add_argument("period", type=float, help="seconds of one beat")
    ap.add_argument("first", type=float, help="seconds of the first beat")
    ap.add_argument("from_beat", type=int, help="first beat to read")
    ap.add_argument("to_beat", type=int, help="beat to stop before")
    a = ap.parse_args(argv)
    line, total = tones(bt.read(a.piece), bt.RATE, a.period, a.first, a.from_beat, a.to_beat)
    print(f"beats {a.from_beat}-{a.to_beat}, strongest tone of each half beat (bars of 4 beats):")
    for k in range(0, len(line), 8):
        print(f"  beat {a.from_beat + k // 2:3d}: " + " ".join(f"{n:>2}" for n in line[k:k + 8]))
    if total.sum() == 0:
        return
    order = np.argsort(total)[::-1]
    print("  tones by weight: " + ", ".join(f"{NAMES[i]} {100 * total[i] / total.sum():.0f}%" for i in order[:7]))
    r, name = key(total)
    print(f"  key by the weights: {name} (fit {r:.2f})")


if __name__ == "__main__":
    main()
