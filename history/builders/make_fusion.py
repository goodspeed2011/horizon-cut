"""Write a draft of the version 3 score: a modern beat made in code under the old instruments. Scratch helper.
Run from the repository root:
    GAUGE_SCRATCH=<folder> python history/builders/make_fusion.py NAME ['{"knob": value}']

The draft score (fusion-NAME.json) and its sound (fusion-NAME.wav) go into <folder>; without GAUGE_SCRATCH that is
the system's temporary folder. A draft sound that exists is not replaced: give the next draft another name."""
import json, os, subprocess, sys, pathlib, tempfile
S = pathlib.Path(os.environ.get("GAUGE_SCRATCH") or tempfile.gettempdir())
HERE = pathlib.Path(__file__).resolve().parent
def ramp(n, lo, hi): return [round(lo + (hi - lo) * k / max(1, n - 1), 3) for k in range(n)]
def rng(a, b, step=1.0):
    out, x = [], a
    while x < b - 1e-9: out.append(round(x, 4)); x += step
    return out
E2, CS2, A1, B1, E1 = 82.41, 69.30, 55.0, 61.74, 41.2
N = {"E3": [7, 30], "E3L": [35], "FS3": [2, 27], "GS3": [16, 24, 26], "B3": [1, 21], "B3L": [15, 23], "CS4": [12], "CS4L": [22],
     "E4": [6, 11, 32], "E4L": [3, 10], "FS4": [4, 9], "FS4L": [29], "GS4": [5], "E2": [0, 13], "B2": [28]}
_used = {}
def note(name):
    k = _used.get(name, 0); _used[name] = k + 1
    return N[name][k % len(N[name])]

def score(note_text="", kick=0.9, bass=0.42, clap=0.4, hat=0.13, snare=0.3, gaya=0.6, buk=0.75, gong=0.3, jing=0.55, bed=0.3,
          tone_up=0.0, rush=0.4, wet=0.12, open_hat=0.1):
    X = [(0, "E4"), (.5, "GS4"), (1, "FS4"), (2, "E4"), (2.5, "CS4"), (3, "B3"), (3.5, "CS4")]
    Y = [(0, "E4"), (1, "FS4"), (1.5, "E4"), (2, "CS4"), (2.5, "B3"), (3, "GS3")]
    riff = [(0, "E3L"), (1.5, "B3"), (2, "E4"), (3, "FS4"), (3.5, "GS4"), (4, "E4L"), (5.5, "CS4"), (6, "B3"), (7, "GS3")]      # the opening, sparse
    for bar, phrase in ((8, X), (12, Y), (18, X), (22, Y)):
        riff += [(bar + b, n) for b, n in phrase]
    riff += [(16, "E3L"), (17, "B2")]                                                                                         # under the tiger
    riff += [(26, "B3"), (26.5, "CS4"), (27, "E4"), (27.5, "FS4"), (28, "GS4"), (28.5, "FS4"), (29, "GS4"), (29.5, "GS4")]    # the climb
    riff += [(33, "E4L"), (33.5, "B3L"), (34, "E3L")]                                                                         # after the title
    riff.sort()
    rb = [b for b, _ in riff]
    rg = [round(gaya * (0.75 if b < 8 else 1.0 if b < 26 else 1.15 if b < 32 else 0.7), 3) for b in rb]
    kicks = [8, 8.75, 10, 10.5, 12, 12.75, 14, 14.5, 18, 18.75, 20, 20.5, 22, 22.75, 24, 24.5] + rng(26, 30) + rng(30, 32, 0.5) + [32]
    roots = {8: E2, 10: E2, 12: CS2, 14: CS2, 18: A1, 20: B1, 22: E2, 24: CS2}
    bass_at, bass_hz, bass_len = [], [], []
    for start, hz in roots.items():
        for off, ln in ((0, 0.6), (0.75, 1.1)) if start % 4 in (0, 2) and (start // 2) % 2 == 0 else ((0, 0.4), (0.5, 1.35)):
            bass_at.append(start + off); bass_hz.append(hz); bass_len.append(ln)
    for b in rng(26, 28): bass_at.append(b); bass_hz.append(B1); bass_len.append(0.8)
    for b in rng(28, 30): bass_at.append(b); bass_hz.append(CS2); bass_len.append(0.8)
    for b in rng(30, 31.5, 0.5): bass_at.append(b); bass_hz.append(B1 * 2); bass_len.append(0.4)
    bass_at.append(32); bass_hz.append(E1 * 2); bass_len.append(3.0)
    hats = rng(4, 8, 0.5) + rng(8, 16, 0.5) + [11.75, 15.625, 15.75, 15.875] + rng(18, 26, 0.5) + [21.75, 25.625, 25.75, 25.875] + rng(26, 30, 0.25)
    hats = sorted(set(hats))
    hat_gain = [round(hat * (0.5 + 0.5 * (b - 4) / 4 if b < 8 else 0.8 if (b * 2) % 2 else 1.0) * (1.25 if b >= 26 else 1.0), 3) for b in hats]
    opens = rng(18.5, 26, 1.0)
    sn = [7, 7.5, 7.75, 17.5, 17.75] + rng(26, 28, 0.5) + rng(28, 30, 0.25) + rng(30, 31.75, 0.125)
    sn_gain = [round(snare * g, 3) for g in [0.7, 0.8, 0.9, 0.8, 0.9] + ramp(4, 0.5, 0.7) + ramp(8, 0.6, 0.9) + ramp(14, 0.8, 1.8)]
    ticks = rng(12.25, 16, 0.5) + rng(18.25, 26, 0.5)
    run_half, run_quarter = rng(26, 30, 0.5), rng(30, 32, 0.25)
    T = 32 * 16 / 25
    return {
     "version": 3, "note": note_text, "rate": 48000, "peak_db": -1.0, "fade_out": 1.2, "room": {"seconds": 1.6, "wet": wet},
     "layers": [
      {"kind": "tone", "hz": [E1, E2], "beat": 0.25,
       "points": [[t, d + tone_up] for t, d in [[0, -12], [4.9, -8], [5.2, -26], [10.1, -26], [10.3, -17], [11.4, -19], [11.6, -28], [T - 0.1, -28], [T + 0.05, -6], [T + 2.5, -14], [24.0, -26]]] + [[24.96, -60]]},
      {"kind": "span", "source": "bed.mp3", "tune": 2, "start": 0.0, "length": 26.0, "frames": [0], "gain": [bed], "fade": [1.2, 2.0], "bright": 4, "bright_from": 900},
      {"kind": "at", "source": "gayageum.mp3", "beats": rb, "notes": [note(n) for _, n in riff], "gain": rg, "max_len": 1.6, "pan": 0.15, "bright": 8, "bright_from": 700},
      {"kind": "span", "source": "buk.mp3", "tune": 0.48, "start": 13.66, "length": 1.6, "fade": [0.002, 0.5],
       "beats": [0, 2, 4, 6, 8, 12, 16, 18, 22, 32, 35], "gain": [round(buk * g, 3) for g in (0.9, 0.5, 0.95, 0.55, 0.8, 0.7, 0.85, 0.8, 0.7, 1.4, 0.4)]},
      {"kind": "drum", "voice": "kick", "beats": kicks, "gain": [round(kick * (1.2 if b == 32 else 1.1 if b >= 30 else 1.0), 3) for b in kicks], "dry": True},
      {"kind": "bass", "beats": bass_at, "hz": bass_hz, "lengths": bass_len, "gain": bass, "dry": True},
      {"kind": "drum", "voice": "clap", "beats": [9, 11, 13, 15, 19, 21, 23, 25, 32], "gain": clap},
      {"kind": "drum", "voice": "hat", "beats": hats, "gain": hat_gain, "dry": True, "pan": 0.2},
      {"kind": "drum", "voice": "open_hat", "beats": opens, "gain": open_hat, "dry": True, "pan": -0.2},
      {"kind": "drum", "voice": "snare", "beats": sn, "gain": sn_gain},
      {"kind": "span", "source": "kkwaenggwari.mp3", "tune": -1, "start": 4.70, "length": 0.22, "fade": [0.001, 0.08], "bright": 6, "bright_from": 900,
       "beats": ticks + run_half + run_quarter,
       "gain": [round(gong * g, 3) for g in ramp(len(ticks), 0.5, 0.8) + ramp(len(run_half), 0.9, 1.2) + ramp(len(run_quarter), 1.5, 2.3)]},
      {"kind": "span", "source": "kkwaenggwari.mp3", "tune": -1, "start": 3.79, "length": 0.9, "fade": [0.001, 0.4], "bright": 6, "bright_from": 900,
       "beats": [8, 16, 18, 32], "gain": [round(gong * g, 3) for g in (1.0, 1.4, 1.0, 1.8)]},
      {"kind": "span", "source": "janggu.mp3", "tune": -0.55, "start": 14.625, "length": 1.9, "beats": [8, 8.5, 16, 32], "gain": [0.5, 0.35, 0.4, 0.55], "fade": [0.002, 0.4], "bright": 8},
      {"kind": "rush", "to_frame": 128, "length": 1.0, "band": [600, 9000], "gain": round(rush * 0.6, 3)},
      {"kind": "rush", "to_frame": 288, "length": 0.6, "band": [600, 9000], "gain": round(rush * 0.5, 3)},
      {"kind": "rush", "to_frame": 512, "length": 2.6, "band": [500, 10000], "gain": rush},
      {"kind": "span", "source": "jing.mp3", "tune": 0.86, "start": 21.9, "length": 8.4, "beats": [0, 16, 32], "gain": [round(jing * g, 3) for g in (0.35, 0.3, 1.0)], "fade": [0.002, 1.5]},
     ]}

if __name__ == "__main__":
    name = sys.argv[1]
    knobs = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    sc = score(**knobs)
    out = S / f"fusion-{name}.wav"
    if out.exists(): raise SystemExit(f"{out} exists; give the draft another name")
    (S / f"fusion-{name}.json").write_text(json.dumps(sc, ensure_ascii=False, indent=1))
    subprocess.run([sys.executable, "tools/sound.py", "edits/cut-v5.json", str(S / f"fusion-{name}.json"), "--raw", "media/sound-raw", "--out", str(out)], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, str(HERE.parents[1] / "tools" / "sound_profile.py"), str(out), "edits/cut-v5.json"], check=True)
    subprocess.run([sys.executable, "tools/beat.py", "edits/cut-v5.json", "--sound", str(out)], check=True)
