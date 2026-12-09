"""A profile of a film's soundtrack in numbers, to compare the sound of one film with another's.

    python tools/sound_profile.py FILM_OR_SOUND [CUTS.json] [FILM_OR_SOUND [CUTS.json] ...]
    python tools/sound_profile.py renders/reference.mp4 renders/cut-v6.mp4 edits/cut-v6.json

In: one or more video or sound files (anything ffmpeg reads). A file may be followed by a JSON cut list of the
same film: an edit list with "shots" holding "frames" (and "fps", 25 if left out), or "shots" holding
"start_frame". The cut list belongs to the file just before it.

Out: printed only, nothing is written. For every file: level over time (half-second windows), the spread of
the level, where the energy sits in the spectrum, the brightness, how many strokes a second and whether they
fall on a steady pulse (the period found may be a whole number of beats rather than one), how the level builds from the first third to the last, the tones held through the piece,
and (with a cut list) how many cuts carry a stroke within 60 ms.
"""
import argparse
import json
import pathlib
import subprocess

import numpy as np

SR = 22050
BANDS = [("under 60", 0, 60), ("60-120", 60, 120), ("120-250", 120, 250), ("250-500", 250, 500),
         ("500-1k", 500, 1000), ("1k-2k", 1000, 2000), ("2k-4k", 2000, 4000), ("4k-8k", 4000, 8000),
         ("over 8k", 8000, 99999)]


def read(path):
    """The sound of a file as mono samples at SR, read with ffmpeg."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-vn", "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def db(x):
    return 20 * np.log10(np.maximum(x, 1e-9))


def stft(x, n=2048, hop=512):
    w = np.hanning(n)
    frames = 1 + (len(x) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(frames)[:, None]
    return np.abs(np.fft.rfft(x[idx] * w, axis=1)), hop


def cuts_of(cut):
    """Seconds of every cut (the start of every shot but the first) of an edit list, given as a dict."""
    fps = cut.get("fps", 25)
    out, f = [], 0
    for s in cut["shots"]:
        if "start_frame" in s:
            out.append(s["start_frame"] / fps)
        else:
            out.append(f / fps)
            f += s["frames"]
    return out[1:]


def strokes(x, sr=SR):
    """(times of the strokes in seconds, the stroke envelope, its hop in samples): rises in the spectrum."""
    S, hop = stft(x)
    logS = np.log1p(30 * S)
    flux = np.maximum(logS[1:] - logS[:-1], 0).sum(axis=1)
    flux = flux / (flux.max() + 1e-9)
    t = (np.arange(len(flux)) + 1) * hop / sr
    thr = np.median(flux) + 0.12
    peaks = [i for i in range(2, len(flux) - 2) if flux[i] > thr and flux[i] == flux[i - 2:i + 3].max()]
    keep = []
    for i in peaks:
        if not keep or t[i] - t[keep[-1]] > 0.07:
            keep.append(i)
    # The rise is found between two analysis windows, and a window starts well before the stroke it reports.
    # Each stroke is placed where the level rises most (5 ms steps) inside the window that showed the rise.
    n, step = 2048, max(1, int(0.005 * sr))
    on = []
    for i in keep:
        a = (i + 1) * hop
        seg = x[a:a + n]
        env = np.sqrt(np.add.reduceat(seg ** 2, np.arange(0, len(seg), step)) / step)
        rise = np.diff(env)
        on.append((a + (int(np.argmax(rise)) + 1) * step) / sr if len(rise) else t[i])
    return np.asarray(on), flux, hop


def measure(x, sr=SR, cuts=None):
    """Every number of the profile, as a dict. x: mono samples at sr."""
    dur = len(x) / sr
    win = sr // 2
    m = {"seconds": dur,
         "level_half_seconds_db": [float(db(np.sqrt(np.mean(x[i:i + win] ** 2)))) for i in range(0, len(x) - win + 1, win)],
         "rms_db": float(db(np.sqrt(np.mean(x ** 2))))}
    n50 = int(0.05 * sr)
    short = np.array([np.sqrt(np.mean(x[i:i + n50] ** 2)) for i in range(0, len(x) - n50, n50)])
    sdb = db(short)
    m["p95_db"], m["p50_db"], m["p10_db"] = (float(np.percentile(sdb, p)) for p in (95, 50, 10))
    m["spread_db"] = m["p95_db"] - m["p10_db"]
    m["thirds_db"] = [float(db(np.sqrt(np.mean(x[int(a * len(x)):int(b * len(x))] ** 2))))
                      for a, b in ((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1))]
    S, _ = stft(x)
    freqs = np.fft.rfftfreq(2048, 1 / sr)
    P = (S ** 2).sum(axis=0)
    tot = P.sum() + 1e-12
    m["bands_pct"] = {name: float(100 * P[(freqs >= lo) & (freqs < hi)].sum() / tot) for name, lo, hi in BANDS}
    cen = (S * freqs).sum(axis=1) / (S.sum(axis=1) + 1e-9)
    m["brightness_hz"] = float(np.median(cen))
    on, flux, hop = strokes(x, sr)
    m["strokes"] = [float(v) for v in on]
    m["strokes_per_second"] = len(on) / dur
    m["strokes_by_quarter"] = [int(((on >= q * dur / 4) & (on < (q + 1) * dur / 4)).sum()) for q in range(4)]
    env = flux - flux.mean()
    ac = np.correlate(env, env, "full")[len(env) - 1:]
    ac /= ac[0] + 1e-9
    lo, hi = int(0.25 * sr / hop), int(1.5 * sr / hop)
    k = lo + int(np.argmax(ac[lo:hi]))
    m["pulse_seconds"], m["pulse_strength"] = k * hop / sr, float(ac[k])
    m["sounding_share"] = float(np.mean(sdb > m["p95_db"] - 25))
    med_spec = np.median(S, axis=0)
    m["held_tones_hz"] = [float(freqs[i]) for i in sorted(np.argsort(med_spec)[-6:][::-1])]
    if cuts is not None:
        m["cuts"] = len(cuts)
        m["cuts_with_stroke"] = sum(1 for c in cuts if len(on) and np.min(np.abs(on - c)) <= 0.06)
    return m


def report(name, m):
    print(f"== {name}: {m['seconds']:.2f} s")
    print("  level each half second (dBFS): " + " ".join(f"{v:.0f}" for v in m["level_half_seconds_db"]))
    print(f"  overall {m['rms_db']:.1f} dBFS rms; 50 ms levels: loud end (p95) {m['p95_db']:.1f}, "
          f"middle {m['p50_db']:.1f}, quiet end (p10) {m['p10_db']:.1f}  -> spread {m['spread_db']:.1f} dB")
    print("  first / middle / last third: " + " / ".join(f"{v:.1f}" for v in m["thirds_db"]) + " dBFS")
    print("  where the energy is (%): " + "  ".join(f"{k} {v:.1f}" for k, v in m["bands_pct"].items()))
    print(f"  brightness (centre of the spectrum): median {m['brightness_hz']:.0f} Hz")
    print(f"  strokes: {len(m['strokes'])} in all, {m['strokes_per_second']:.1f} a second; by quarter of the film: "
          + " ".join(str(v) for v in m["strokes_by_quarter"]))
    print(f"  steadiest pulse: every {m['pulse_seconds']:.2f} s ({60 / m['pulse_seconds']:.0f} a minute), "
          f"strength {m['pulse_strength']:.2f} (0 none, 1 perfectly regular)")
    print(f"  share of time within 25 dB of the loud end: {100 * m['sounding_share']:.0f}%")
    print("  held tones (strongest in the median spectrum): " + ", ".join(f"{v:.0f} Hz" for v in m["held_tones_hz"]))
    if "cuts" in m:
        print(f"  cuts with a stroke within 60 ms: {m['cuts_with_stroke']} of {m['cuts']}")


def pairs(items):
    """[(sound file, cut list or None)] from the command line: a .json item belongs to the file before it."""
    out = []
    for item in items:
        if item.endswith(".json"):
            if not out or out[-1][1] is not None:
                raise SystemExit(f"{item}: a cut list must follow the sound file it belongs to")
            out[-1] = (out[-1][0], item)
        else:
            out.append((item, None))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("items", nargs="+", metavar="FILE", help="a video or sound file, optionally followed by its cut list (.json)")
    a = ap.parse_args(argv)
    for path, cut in pairs(a.items):
        cuts = cuts_of(json.loads(pathlib.Path(cut).read_text(encoding="utf-8"))) if cut else None
        report(pathlib.Path(path).name, measure(read(path), SR, cuts))


if __name__ == "__main__":
    main()
