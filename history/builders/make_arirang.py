"""Write edits/sound-v5.json: the score of version 3 with its zither riff replaced by the refrain of Arirang.
Run from the repository root:  python history/builders/make_arirang.py edits/sound-v3.json edits/sound-v5.json"""
import json, pathlib, sys

src, dst = (pathlib.Path(a) for a in sys.argv[1:3])
v3 = json.loads(src.read_text(encoding="utf-8"))
layers = [dict(L) for L in v3["layers"]]
old = layers[2]
assert old["source"] == "gayageum.mp3" and old["kind"] == "at"

# the notes of the recording, by the tone they play in the scale on E (do re mi sol la = E F# G# B C#)
SOL, SOL_LONG = [1, 21], 23          # B3
LA = 22                               # C#4
DO, DO_LONG = [11, 32, 6], 3          # E4
RE, RE_LONG = [4, 9], 29              # F#4
MI = 5                                # G#4
LOW_E2, LOW_B2, LOW_E3, LOW_FS3, LOW_GS3 = 13, 28, 30, 2, 16
sway = {"fall": 0.15, "hold": 0.0, "over": 0.1, "shake": 0.35, "hz": 5.0, "after": 0.3, "grow": 0.4}   # a light vibrato

# The refrain as written in 9/8 (three beats of three to the bar), bar by bar, in eighths:
#   1  sol 5, la 1, sol 2, la 1          2  do 5, re 1, do 2, re 1       3  mi 3, re 1, mi 1, re 1, do 2, la 1
#   4  sol 5, la 1, sol 1, la 1, rest    5  as 2                          6  mi 2, re 1, do 2, la 1, sol 2, la 1
#   7  do 5, re 1, do 3                  8  do 6, rest
# Here every bar is given four straight beats, the lengths kept in proportion, so that the beat of version 3
# stays as it is. (beat in the bar, note, weight)
k = iter(range(100))
def short(group):
    return group[next(k) % len(group)]
bars = {
    1: [(0, SOL_LONG, 1.0, sway), (2, LA, 0.8, None), (2.5, short(SOL), 0.9, None), (3.5, LA, 0.8, None)],
    2: [(0, DO_LONG, 1.0, sway), (2, short(RE), 0.8, None), (2.5, short(DO), 0.9, None), (3.5, short(RE), 0.8, None)],
    3: [(0, MI, 1.15, None), (1.5, short(RE), 0.85, None), (2, MI, 0.95, None), (2.5, short(RE), 0.85, None),
        (3, short(DO), 0.95, None), (3.5, LA, 0.85, None)],
    4: [(0, SOL_LONG, 1.0, None), (2, LA, 0.85, None), (2.5, short(SOL), 0.9, None), (3, LA, 0.9, None)],
    5: [(0, DO_LONG, 1.05, sway), (2, short(RE), 0.85, None), (2.5, short(DO), 0.95, None), (3.5, short(RE), 0.85, None)],
    6: [(0, MI, 1.2, None), (1, short(RE), 0.9, None), (1.5, short(DO), 1.0, None), (2.5, LA, 0.9, None),
        (3, short(SOL), 0.95, None), (3.5, LA, 0.9, None)],
    7: [(0, DO_LONG, 1.1, None), (2, short(RE), 0.9, None), (2.5, short(DO), 1.0, None)],
    8: [(0, DO_LONG, 1.1, None)],
}
level = {1: 0.8, 2: 0.9, 3: 1.1, 4: 1.05, 5: 1.1, 6: 1.15, 7: 1.15, 8: 1.1}     # soft alone at first, full with the beat
z = []
for bar, notes in bars.items():
    for at, note, weight, bend in notes:
        z.append((4 * (bar - 1) + at, note, bend, level[bar] * weight))
# a low string under the first beat of each bar
for at, note, gain in ((0, LOW_B2, 0.5), (4, LOW_E3, 0.5), (8, LOW_E3, 0.6), (12, LOW_B2, 0.55), (16, LOW_E2, 0.6),
                       (20, LOW_E3, 0.6), (24, LOW_E3, 0.6)):
    z.append((at, note, None, gain))
# the last four beats before the title: the strings run upward, faster as the cuts do; the last eighth stays empty
run = [(29, LOW_E2), (29.5, LOW_B2), (30, LOW_E3), (30.25, LOW_FS3), (30.5, LOW_GS3), (30.75, SOL[0]), (31, LA), (31.25, DO[0])]
z += [(at, note, None, 0.7 + 0.06 * i) for i, (at, note) in enumerate(run)]
# the title: the tune comes home, and its first three tones once more, quietly
z += [(32, DO_LONG, sway, 1.2), (32, LOW_E2, None, 0.8), (34, SOL[1], None, 0.6), (34.5, LA, None, 0.6), (35, DO[1], None, 0.7)]
z.sort(key=lambda e: e[0])
layers[2] = {"kind": "at", "source": "gayageum.mp3", "beats": [e[0] for e in z], "notes": [e[1] for e in z],
             "bends": [e[2] for e in z], "gain": [round(e[3], 3) for e in z], "max_len": old["max_len"],
             "pan": old["pan"], "bright": old["bright"], "bright_from": old["bright_from"]}
note = ("Version 5: the score of version 3 with one thing changed, the tune. The maker found the score of version 4 "
        "thudding and without beauty, worse than version 3, and asked for music that is known as Korean on first hearing "
        "and has a soul. So the zither no longer plays a riff of our own: it plays the refrain of Arirang, the folk song, "
        "once through, its eight bars on the eight four-beat stretches of the film. The song is written in 9/8; each bar "
        "is given four straight beats here with the lengths kept in proportion, so the beat stays as in version 3. "
        "Bars 1 and 2 are played alone over the opening; the beat comes in with bar 3, the highest of the tune; the long "
        "first tone of bar 5 is the stop on the tiger; bar 8 comes home four beats before the title, the strings run "
        "upward, and the same tone falls on the title. Tones are louder where the tune rises and softer in passing; four "
        "long tones have a light vibrato. Drums, bass, gongs and everything else are those of version 3, unchanged. "
        "Not judged by ear before it went to the maker.")
out = dict(v3, version=5, note=note, layers=layers)
dst.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("zither notes:", len(z), "| first:", z[:5])
