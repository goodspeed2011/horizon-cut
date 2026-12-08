"""What a piece plays, read from its spectrum: the strongest tone of every half beat, and its key.
Run from the repository root:
    PYTHONPATH=tools python tools/gauges/hear.py <piece> <period> <first> <from beat> <to beat>
<period> and <first> are the seconds of one beat and of the first beat, as tools/pulse.py prints them.
Nothing is written."""
import sys, numpy as np, beat as bt
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])

def chroma(seg, rate, low=70.0, high=2000.0):
    n = 1 << int(np.ceil(np.log2(max(len(seg), 8192) * 2)))
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n)) ** 2
    hz = np.fft.rfftfreq(n, 1 / rate)
    keep = (hz >= low) & (hz < high)
    midi = 69 + 12 * np.log2(hz[keep] / 440.0)
    out = np.zeros(12)
    np.add.at(out, np.round(midi).astype(int) % 12, sp[keep])
    # the strongest single peak, for the tone and how far it is from the tempered pitch
    k = int(np.argmax(sp * keep))
    return out, float(hz[k]), float(midi[np.argmax(sp[keep])] - round(midi[np.argmax(sp[keep])]))

def key(total):
    best = max(((np.corrcoef(np.roll(prof, k), total)[0, 1], NAMES[k] + mode) for k in range(12)
                for prof, mode in ((MAJOR, " major"), (MINOR, " minor"))))
    return best

path, period, first, a, b = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
mono = bt.read(path)
rate = bt.RATE
line, total = [], np.zeros(12)
for h in range(2 * a, 2 * b):
    t0 = first + h * period / 2
    seg = mono[max(0, int(t0 * rate)):int((t0 + period / 2) * rate)]
    if len(seg) < 100:
        break
    c, hz, cents = chroma(seg, rate)
    total += c / (c.sum() + 1e-12)
    level = 10 * np.log10(np.mean(seg ** 2) + 1e-12)
    line.append(f"{NAMES[int(np.argmax(c))]:>2}" if level > -45 else " .")
print(f"beats {a}-{b}, strongest tone of each half beat (bars of 4 beats):")
for k in range(0, len(line), 8):
    print(f"  beat {a + k // 2:3d}: " + " ".join(line[k:k + 8]))
order = np.argsort(total)[::-1]
print("  tones by weight: " + ", ".join(f"{NAMES[i]} {100 * total[i] / total.sum():.0f}%" for i in order[:7]))
r, name = key(total)
print(f"  key by the weights: {name} (fit {r:.2f})")
