"""Write edits/sound-v4.json: the score of version 3 played the Korean way.
Run from the repository root:
    PYTHONPATH=tools python history/builders/make_jangdan.py edits/sound-v3.json edits/sound-v4.json media/sound-raw"""
import json, pathlib, sys
import numpy as np
import sound as sd

src, dst, raw = (pathlib.Path(a) for a in sys.argv[1:4])
v3 = json.loads(src.read_text(encoding="utf-8"))
old = {i: L for i, L in enumerate(v3["layers"])}
T = 1 / 3                                                     # a third of a beat: the long-short of jajinmori
RATE = 48000


def late(layer, beat=26):
    """The strokes of a version 3 layer from `beat` on, as (beats, gains)."""
    g = sd.gains(layer, len(layer["beats"]))
    keep = [(b, x) for b, x in zip(layer["beats"], g) if b >= beat]
    return [b for b, _ in keep], [x for _, x in keep]


def stroke_start(name, near):
    """Where the stroke nearest to `near` seconds begins in a recording, to the sample."""
    a = sd.load(raw / name, RATE)
    starts = np.array(sd.onsets(sd.mono(a), RATE)) / RATE
    return round(float(starts[np.argmin(np.abs(starts - near))]) - 0.003, 4)


layers = []
# --- what stays: the held low E, the three rushes of noise, the large gong
layers.append(old[0])
bed = dict(old[1]); bed["tune"] = 0                             # as recorded it holds E, A, F sharp, B and D: the mode
layers.append(bed)
layers += [old[13], old[14], old[15], old[16]]

# --- the zither, in the mode of the southern songs on E: E held straight, B below it shaken wide,
#     and the tone above that breaks from G down to F sharp
LA, LA_LONG, LA_LOW, LOW = [11, 32, 6], [3, 10], 30, 13      # E4 short, E4 long, E3, E2
MI, MI_LONG, MI_LOW = [1, 21], 23, 28                         # B3 short, B3 long, B2
SI, SI_LONG = [4, 9], 29                                      # F sharp 4 short and long
shake = {"fall": 0.4, "hold": 0.0, "over": 0.1, "shake": 0.9, "hz": 5.0, "after": 0.1, "grow": 0.25}
shake_slow = {"fall": 0.45, "hold": 0.0, "over": 0.12, "shake": 1.0, "hz": 4.2, "after": 0.12, "grow": 0.5}
small = {"fall": 0.2, "hold": 0.0, "over": 0.08, "shake": 0.45, "hz": 5.5, "after": 0.08, "grow": 0.15}
brk = {"from": 1.0, "hold": 0.07, "over": 0.08}
brk_cry = {"from": 1.0, "hold": 0.10, "over": 0.12, "shake": 0.5, "hz": 4.5, "after": 0.5, "grow": 0.4}
z = []                                                         # (beat, note, bend, gain)
# the opening: slow, free, one tone at a time
z += [(0, LOW, None, 0.8), (0, MI_LONG, shake_slow, 0.9), (1.5, LA_LONG[0], None, 0.85), (3, SI_LONG, brk_cry, 0.9),
      (4, LA_LONG[1], None, 0.9), (5, MI_LONG, shake, 0.9), (6, SI_LONG, brk, 0.9), (6 + 2 * T, LA[0], None, 0.8),
      (7, MI[1], small, 0.8), (7 + 2 * T, LA[1], None, 0.85)]
# the first groove: a bar and a half in three, then two beats in two
z += [(8, LA[0], None, 1.05), (8, LA_LOW, None, 0.7), (9, SI[0], brk, 1.0), (10, LA[1], None, 1.0),
      (10 + 2 * T, MI[0], None, 0.9), (11, MI_LONG, shake, 1.05),
      (12, LA[2], None, 1.0), (12 + 2 * T, SI[1], brk, 0.95), (13, LA[0], None, 1.0), (13 + 2 * T, MI[1], small, 0.9),
      (14, SI[0], brk, 1.0), (14.5, LA[1], None, 1.0), (15, MI[0], None, 1.0), (15.25, LA[2], None, 0.9),
      (15.5, MI[1], None, 1.0)]
# the tiger: everything stops; one broken tone that cries, then the shaken one
z += [(16, LOW, None, 0.7), (16, SI_LONG, brk_cry, 1.0), (17, MI_LONG, shake_slow, 0.8)]
# the second groove, two bars in three; the shaken tone holds over the tea field
z += [(18, LA[0], None, 1.1), (18, LA_LOW, None, 0.75), (19, SI[1], brk, 1.05), (20, LA[1], None, 1.05),
      (20 + 2 * T, MI[0], None, 0.95), (21, MI_LONG, shake, 1.1),
      (22, LA[2], None, 1.05), (22 + 2 * T, SI[0], brk, 1.0), (23, LA[0], None, 1.05), (23 + 2 * T, MI[1], small, 0.95),
      (24, MI_LONG, shake, 1.1), (25, LA[1], None, 1.05), (25 + 2 * T, SI[1], brk, 1.0)]
# the run to the title, in two: faster and faster
for k, b in enumerate(np.arange(26, 30, 0.5)):
    n, bend = [(LA[0], None), (LA[1], None), (SI[k // 4 % 2], brk), (LA[2], None)][k % 4]
    z.append((float(b), n, bend, 1.0 + 0.02 * k))
z += [(30, MI[0], None, 1.1), (30.25, LA[0], None, 1.1), (30.5, SI[0], brk, 1.15), (30.75, LA[1], None, 1.15),
      (31, MI[1], None, 1.2), (31.25, LA[2], None, 1.2)]
# the title and after
z += [(32, LOW, None, 0.9), (32, LA_LONG[0], None, 1.1), (32, MI_LONG, shake_slow, 1.0), (33.5, SI_LONG, brk_cry, 0.9),
      (35, LA_LONG[1], None, 0.85), (35, MI_LOW, None, 0.7)]
z = [(b, n, w, g * (1.3 if 8 <= b < 32 else 1.0)) for b, n, w, g in z]      # in front of the beat: it carries the mode
z.sort(key=lambda e: e[0])
layers.append({"kind": "at", "source": "gayageum.mp3", "beats": [round(e[0], 4) for e in z], "notes": [e[1] for e in z],
               "bends": [e[2] for e in z], "gain": [round(e[3], 3) for e in z], "max_len": 1.6, "pan": 0.15,
               "bright": 8, "bright_from": 700})

# --- the hourglass drum plays the cycle: both heads (deong), the low head (kung), the stick (deok)
KUNG = {"start": stroke_start("janggu.mp3", 0.63), "length": 0.32}
DEOK = {"start": stroke_start("janggu.mp3", 9.13), "length": 0.165}
DEONG = {"start": stroke_start("janggu.mp3", 14.63), "length": 0.9}
kung, deok, deong = [], [], []                                 # (beat, gain)
kung += [(4, 0.3), (6, 0.3)]                                   # under the opening, far away
deok += [(7 + T, 0.3), (7 + 2 * T, 0.42)]
# jajinmori, a bar: deong . . | kung . . | kung . deok | kung . .
def bar(at, level=1.0, busy=False):
    deong.append((at, 0.6 * level))
    kung.extend([(at + 1, 0.5 * level), (at + 2, 0.5 * level), (at + 3, 0.5 * level)])
    deok.append((at + 2 + 2 * T, 0.6 * level))
    if busy:                                                   # the fuller way: a stick stroke before every beat
        deok.extend([(at + 2 * T, 0.45 * level), (at + 1 + 2 * T, 0.5 * level)])
def roll(at, level=1.0):                                       # deo-reo-reo-reo: four light stick strokes
    deok.extend([(at + k / 6, (0.5 - 0.07 * k) * level) for k in range(4)])
bar(8)
deong.append((12, 0.6)); deok.append((12 + 2 * T, 0.55)); kung.append((13, 0.5)); deok.append((13 + 2 * T, 0.6))
# two beats in two (the way of hwimori), louder into the stop
deong += [(14, 0.62), (14.5, 0.66)]; kung += [(15, 0.6), (15.5, 0.66)]; deok += [(15.25, 0.62), (15.75, 0.7)]
deong.append((16, 0.55))
bar(18, 1.05); roll(21 + T, 0.9)
bar(22, 1.1, busy=True); roll(25 + T, 1.0)
for at, lv in ((26, 1.1), (28, 1.2)):
    deong += [(at, 0.6 * lv), (at + 0.5, 0.6 * lv)]; kung += [(at + 1, 0.55 * lv), (at + 1.5, 0.55 * lv)]
    deok += [(at + 1.25, 0.6 * lv), (at + 1.75, 0.45 * lv)]
deong += [(30, 0.78), (30.5, 0.8)]; deok += [(30.25, 0.7), (30.75, 0.74), (31.25, 0.8)]; kung += [(31, 0.74)]
deong.append((32, 0.7))
for name, part, hits, fade in (("kung", KUNG, kung, [0.002, 0.08]), ("deok", DEOK, deok, [0.001, 0.05]),
                                ("deong", DEONG, deong, [0.002, 0.4])):
    hits.sort()
    layers.append({"kind": "span", "source": "janggu.mp3", "tune": old[12]["tune"], "start": part["start"],
                   "length": part["length"], "fade": fade, "bright": 8, "stroke": name,
                   "beats": [round(b, 4) for b, _ in hits], "gain": [round(g, 3) for _, g in hits]})

# --- the barrel drum on the first beat of the bars, as before, and with the cycle where it starts again
buk = dict(old[3]); buk["beats"] = [0, 4, 8, 12, 16, 18, 22, 26, 28, 30, 32, 35]
buk["gain"] = [0.54, 0.45, 0.5, 0.42, 0.51, 0.5, 0.45, 0.5, 0.5, 0.55, 0.84, 0.24]
layers.append(buk)

# --- the small gong: open where a part begins, muted with the stick strokes of the cycle
lb, lg = late(old[10])
ticks = [(12 + 2 * T, 0.28), (13 + 2 * T, 0.3), (14.25, 0.3), (14.75, 0.32), (15.25, 0.34), (15.75, 0.36)]
for k in range(18, 26):
    ticks += [(k + 2 * T, 0.3 + 0.008 * (k - 18))] + ([(k + T, 0.2)] if k >= 22 else [])
ticks = [(b, g * 1.4) for b, g in ticks]                                       # heard beside the stick strokes
ticks += list(zip(lb, lg))
ticks.sort()
layers.append(dict(old[10], beats=[round(b, 4) for b, _ in ticks], gain=[round(g, 3) for _, g in ticks]))
layers.append(dict(old[11], beats=[8, 16, 18, 22, 26, 32], gain=[0.55, 0.77, 0.55, 0.5, 0.6, 0.99]))

# --- the beat made in code: swung in three under the cycle, straight in two where the cycle goes to two
kb, kg = late(old[4]); bb, _ = late(old[5]); sb, sg = late(old[9]); hb, hg = late(old[7])
kick = [(8, .8), (9 + 2 * T, .7), (10, .8), (11 + 2 * T, .7), (12, .8), (13 + 2 * T, .7), (14, .8), (14.5, .8), (15, .8), (15.5, .8),
        (18, .8), (19 + 2 * T, .7), (20, .8), (21 + 2 * T, .7), (22, .8), (23 + 2 * T, .7), (24, .8), (24 + 2 * T, .7), (25 + 2 * T, .75)]
kick += list(zip(kb, kg))
layers.append(dict(old[4], beats=[round(b, 4) for b, _ in kick], gain=[g for _, g in kick]))
E2, B1, A1, D2 = 82.41, 61.74, 55.0, 73.42
bass = [(8, E2, 1.5), (9 + 2 * T, E2, 0.3), (10, B1, 1.5), (11 + 2 * T, B1, 0.3), (12, E2, 1.5), (13 + 2 * T, E2, 0.3),
        (14, A1, 0.45), (14.5, A1, 0.45), (15, B1, 0.45), (15.5, B1, 0.4),
        (18, E2, 1.5), (19 + 2 * T, E2, 0.3), (20, B1, 1.5), (21 + 2 * T, B1, 0.3), (22, E2, 1.5), (23 + 2 * T, E2, 0.3),
        (24, A1, 0.6), (24 + 2 * T, A1, 0.9), (25 + 2 * T, B1, 0.3)]
tail_hz = [E2, E2, D2, B1]                                     # under the run: the mode's own tones, no major third
late_len = [L for b, L in zip(old[5]["beats"], old[5]["lengths"]) if b >= 26]
bass += [(b, tail_hz[min(3, int((b - 26) // 1.5))], L) for b, L in zip(bb, late_len)]
layers.append(dict(old[5], beats=[round(b, 4) for b, _, _ in bass], hz=[h for _, h, _ in bass],
                   lengths=[L for _, _, L in bass]))
layers.append(dict(old[6], beats=[9, 11, 13, 15, 19, 21, 23, 25, 32], gain=[.45, .45, .45, .5, .45, .45, .45, .45, .6]))
hats = [(4 + k + j, (0.25 + 0.04 * k) * (1.0 if j == 0 else 0.8)) for k in range(4) for j in (0, 2 * T)]
for k in list(range(8, 14)) + list(range(18, 26)):
    hats += [(k, 0.5), (k + 2 * T, 0.38)]
hats += [(14 + q / 4, 0.5 if q % 2 == 0 else 0.34) for q in range(8)]
hats += list(zip(hb, hg))
hats.sort()
layers.append(dict(old[7], beats=[round(b, 4) for b, _ in hats], gain=[round(g, 3) for _, g in hats]))
layers.append(dict(old[8], beats=[round(k + 2 * T, 4) for k in (19, 21, 23, 25)], gain=0.36))
snare = [(7 + T, 0.4), (7 + 2 * T, 0.5), (17 + T, 0.4), (17 + 2 * T, 0.5)] + list(zip(sb, sg))
layers.append(dict(old[9], beats=[round(b, 4) for b, _ in snare], gain=[round(g, 3) for _, g in snare]))

note = ("Version 4: the score of version 3 played the Korean way. The maker asked whether version 3 was Korean enough. "
        "It had the instruments and not the playing: a straight four with claps on two and four, and a zither riff in a "
        "major pentatonic scale put together from notes that never move. Three things are changed. "
        "The rhythm: where the cuts fall on whole beats the hourglass drum plays a cycle of four beats of three, in the "
        "manner of jajinmori (both heads on the first beat, the low head on the second, third and fourth, the stick just "
        "before the fourth; a roll of stick strokes leads into the next bar), and the hats, kick and bass swing with it; "
        "where the cuts go to half and quarter beats, before the tiger and in the run to the title, drum and beat go to "
        "two to a beat, in the manner of hwimori. The mode: the zither plays E held straight, the B below it shaken wide, "
        "and above it a tone that breaks from G down to F sharp, which are the three tones the songs of the south-west "
        "are built on; the bass keeps to E, B, A and D and the quiet background is used as recorded, where it holds the "
        "same tones. The left hand: shaken and broken tones are made from the recorded notes by moving their pitch "
        "(\"bends\"; tools/sound.py). Kept from version 3: the held low E, the barrel drum on the first beats, both "
        "gongs, the stop for the tiger, and the run of kick and snare into the title with its empty last eighth. "
        "Put together by measurement and by what is known of this music, not by ear: nobody has listened to it.")
out = {"version": 4, "note": note, "rate": v3["rate"], "peak_db": v3["peak_db"], "fade_out": v3["fade_out"],
       "room": v3["room"], "layers": layers}
dst.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("layers:", len(layers), "| zither notes:", len(z), "| drum strokes: kung", len(kung), "deok", len(deok), "deong", len(deong))
print("strokes cut from the drum recording:", KUNG, DEOK, DEONG)
