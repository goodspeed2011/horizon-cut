"""Write a draft of the v2 score with a few knobs, build it and profile it. Scratch helper.
Run from the repository root:
    GAUGE_SCRATCH=<folder> python history/builders/make_score.py NAME ['{"knob": value}']

The draft score (score-NAME.json) and its sound (draft-NAME.wav) go into <folder>; without GAUGE_SCRATCH that is
the system's temporary folder. A draft sound that exists is not replaced: give the next draft another name."""
import json, os, subprocess, sys, pathlib, tempfile
S = pathlib.Path(os.environ.get("GAUGE_SCRATCH") or tempfile.gettempdir())
HERE = pathlib.Path(__file__).resolve().parent
v1 = json.load(open("edits/sound-v1.json"))
gaya = [l for l in v1["layers"] if l["kind"] == "cuts"][0]
B = [83, 94, 100, 106, 119, 134, 147, 161, 176, 189, 203]
C = [218, 226, 236, 244, 255, 267, 275, 285, 293, 301]
D = [312, 319, 325, 333, 341, 348, 356, 362, 369, 376, 383, 389, 394]
off = [88, 112, 126, 140, 154, 168, 182, 196, 210, 231, 249, 261, 280, 306]
def ramp(n, lo, hi): return [round(lo + (hi - lo) * k / max(1, n - 1), 3) for k in range(n)]

def score(tone_up=0.0, title=1.0, pulse=1.0, bed=0.09, stick=1.0, gaya_gain=(0.3, 0.85), deep=1.0, rush=0.22, note="", kung_tune=5.87, kung_len=0.9, kung_tail=0.3, wet=0.14, points=None, b_gain=(0.34, 0.5), c_gain=(0.52, 0.7), d_gain=(0.72, 1.0), gaya_bright=(6, 2500), stick_bright=(10, 2500), bed_bright=(6, 2500), kung_dark=(0, 140), deep_dark=(0, 120)):
    pts = [[0, -46], [3.3, -32], [8.7, -26], [12.5, -21], [15.9, -15], [16.0, -15], [16.5, -22], [19.0, -36], [20.08, -60]]
    pts = [[t, d + tone_up if d > -55 else d] for t, d in pts]
    if points: pts = points
    return {
     "version": 2, "note": note, "rate": 48000, "peak_db": -1.0, "fade_out": 1.4, "room": {"seconds": 1.8, "wet": wet},
     "layers": [
      {"kind": "tone", "hz": [41.2, 82.4], "beat": 0.25, "points": pts},
      {"kind": "span", "source": "bed.mp3", "tune": 2, "start": 0.0, "length": 26.0, "frames": [0], "gain": [bed], "fade": [1.2, 2.0], "bright": bed_bright[0], "bright_from": bed_bright[1]},
      dict(gaya, gain=list(gaya_gain), bright=gaya_bright[0], bright_from=gaya_bright[1]),
      {"kind": "span", "source": "janggu.mp3", "tune": kung_tune, "start": 10.455, "length": kung_len, "frames": B + C + D,
       "gain": [round(g * pulse, 3) for g in ramp(len(B), *b_gain) + ramp(len(C), *c_gain) + ramp(len(D), *d_gain)], "fade": [0.002, kung_tail], "bright": kung_dark[0], "bright_from": kung_dark[1]},
      {"kind": "span", "source": "janggu.mp3", "tune": -5.9, "start": 10.455, "length": 2.0, "frames": [0, 31, 57, 218, 267, 312, 399],
       "gain": [round(g * deep, 3) for g in (0.5, 0.55, 0.6, 0.8, 0.85, 0.9)] + [round(1.2 * title, 3)], "fade": [0.002, 0.8], "bright": deep_dark[0], "bright_from": deep_dark[1]},
      {"kind": "span", "source": "janggu.mp3", "start": 7.955, "length": 0.14, "frames": off + D,
       "gain": [round(g * stick, 3) for g in ramp(len(off), 0.16, 0.28) + ramp(len(D), 0.3, 0.5)], "fade": [0.001, 0.05], "bright": stick_bright[0], "bright_from": stick_bright[1]},
      {"kind": "span", "source": "janggu.mp3", "tune": -0.55, "start": 14.625, "length": 1.9, "frames": [218, 267, 312, 399],
       "gain": [0.3, 0.4, 0.5, round(0.7 * title, 3)], "fade": [0.002, 0.4], "bright": 8},
      {"kind": "rush", "to_frame": 399, "length": 1.5, "band": [600, 8000], "gain": rush},
      {"kind": "span", "source": "jing.mp3", "tune": 0.86, "start": 21.9, "length": 8.4, "frames": [399], "gain": [round(0.8 * title, 3)], "fade": [0.002, 1.5]},
     ]}

if __name__ == "__main__":
    name = sys.argv[1]
    knobs = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    sc = score(**knobs)
    out = S / f"draft-{name}.wav"
    if out.exists(): raise SystemExit(f"{out} exists; give the draft another name")
    (S / f"score-{name}.json").write_text(json.dumps(sc, ensure_ascii=False, indent=1))
    subprocess.run([sys.executable, "tools/sound.py", "edits/cut-v3.json", str(S / f"score-{name}.json"), "--raw", "media/sound-raw", "--out", str(out)], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, str(HERE.parents[1] / "tools" / "sound_profile.py"), str(out), "edits/cut-v3.json"], check=True)
