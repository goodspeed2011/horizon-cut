"""A profile of a film's soundtrack in numbers, to compare one film's sound with another's.

    python tools/gauges/sound_profile.py FILM_OR_AUDIO [CUTS.json] ...

Run from the repository root.

Reads the sound with ffmpeg (nothing is written). Prints: level over time, how full the sound is between the
strokes, where the energy sits in the spectrum, how many strokes a second and whether they fall on a steady
pulse, how the level builds over the film, and (with a cut list) how many cuts carry a stroke.
"""
import json
import subprocess
import sys

import numpy as np

SR = 22050


def read(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-vn", "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def db(x):
    return 20 * np.log10(np.maximum(x, 1e-9))


def stft(x, n=2048, hop=512):
    w = np.hanning(n)
    frames = 1 + (len(x) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(frames)[:, None]
    return np.abs(np.fft.rfft(x[idx] * w, axis=1)), hop


def cuts_of(path):
    d = json.load(open(path))
    fps = d.get("fps", 25)
    out, f = [], 0
    for s in d["shots"]:
        if "start_frame" in s:
            out.append(s["start_frame"] / fps)
        else:
            out.append(f / fps); f += s["frames"]
    return out[1:]


def profile(path, cuts=None):
    x = read(path)
    dur = len(x) / SR
    print(f"== {path.split('/')[-1]}: {dur:.2f} s")
    # level over time, half-second windows
    win = SR // 2
    lv = [db(np.sqrt(np.mean(x[i:i + win] ** 2))) for i in range(0, len(x) - win + 1, win)]
    print("  level each half second (dBFS): " + " ".join(f"{v:.0f}" for v in lv))
    short = np.array([np.sqrt(np.mean(x[i:i + 1102] ** 2)) for i in range(0, len(x) - 1102, 1102)])   # 50 ms
    sdb = db(short)
    print(f"  overall {db(np.sqrt(np.mean(x ** 2))):.1f} dBFS rms; 50 ms levels: loud end (p95) {np.percentile(sdb, 95):.1f}, "
          f"middle {np.percentile(sdb, 50):.1f}, quiet end (p10) {np.percentile(sdb, 10):.1f}  "
          f"-> spread {np.percentile(sdb, 95) - np.percentile(sdb, 10):.1f} dB")
    thirds = [db(np.sqrt(np.mean(x[int(a * len(x)):int(b * len(x))] ** 2))) for a, b in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1))]
    print(f"  first / middle / last third: {thirds[0]:.1f} / {thirds[1]:.1f} / {thirds[2]:.1f} dBFS")
    S, hop = stft(x)
    freqs = np.fft.rfftfreq(2048, 1 / SR)
    P = (S ** 2).sum(axis=0)
    tot = P.sum()
    bands = [("under 60", 0, 60), ("60-120", 60, 120), ("120-250", 120, 250), ("250-500", 250, 500), ("500-1k", 500, 1000),
             ("1k-2k", 1000, 2000), ("2k-4k", 2000, 4000), ("4k-8k", 4000, 8000), ("over 8k", 8000, 99999)]
    print("  where the energy is (%): " + "  ".join(
        f"{name} {100 * P[(freqs >= lo) & (freqs < hi)].sum() / tot:.1f}" for name, lo, hi in bands))
    cen = (S * freqs).sum(axis=1) / (S.sum(axis=1) + 1e-9)
    print(f"  brightness (centre of the spectrum): median {np.median(cen):.0f} Hz")
    # strokes: rises in the spectrum
    logS = np.log1p(30 * S)
    flux = np.maximum(logS[1:] - logS[:-1], 0).sum(axis=1)
    flux = flux / (flux.max() + 1e-9)
    t = (np.arange(len(flux)) + 1) * hop / SR
    thr = np.median(flux) + 0.12
    peaks = [i for i in range(2, len(flux) - 2) if flux[i] > thr and flux[i] == flux[i - 2:i + 3].max()]
    keep = []
    for i in peaks:
        if not keep or t[i] - t[keep[-1]] > 0.07:
            keep.append(i)
    on = t[keep]
    print(f"  strokes: {len(on)} in all, {len(on) / dur:.1f} a second; by quarter of the film: " + " ".join(
        str(int(((on >= q * dur / 4) & (on < (q + 1) * dur / 4)).sum())) for q in range(4)))
    # steady pulse: autocorrelation of the stroke envelope
    env = flux - flux.mean()
    ac = np.correlate(env, env, "full")[len(env) - 1:]
    ac /= ac[0] + 1e-9
    lo, hi = int(0.25 * SR / hop), int(1.5 * SR / hop)
    k = lo + int(np.argmax(ac[lo:hi]))
    print(f"  steadiest pulse: every {k * hop / SR:.2f} s ({60 / (k * hop / SR):.0f} a minute), strength {ac[k]:.2f} (0 none, 1 perfectly regular)")
    # how much of the time something is sounding (within 25 dB of the loud end)
    print(f"  share of time within 25 dB of the loud end: {100 * np.mean(sdb > np.percentile(sdb, 95) - 25):.0f}%")
    # sustained tone: is there a held note or drone? strongest steady frequencies
    mean_spec = S.mean(axis=0)
    med_spec = np.median(S, axis=0)
    steady = med_spec / (mean_spec + 1e-9)
    top = np.argsort(med_spec)[-6:][::-1]
    print("  held tones (strongest in the median spectrum): " + ", ".join(f"{freqs[i]:.0f} Hz" for i in sorted(top)))
    if cuts:
        hit = sum(1 for c in cuts if len(on) and np.min(np.abs(on - c)) <= 0.06)
        print(f"  cuts with a stroke within 60 ms: {hit} of {len(cuts)}")
    return {"dur": dur}


if __name__ == "__main__":
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        p = args[i]
        c = None
        if i + 1 < len(args) and args[i + 1].endswith(".json"):
            c = cuts_of(args[i + 1]); i += 1
        profile(p, c)
        i += 1
