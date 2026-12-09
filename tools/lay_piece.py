"""Write a score for tools/sound.py that lays whole bars of a played piece on the beats of a film.

    python tools/lay_piece.py SPEC.json OUT_SCORE.json [--film-beat FRAMES] [--fps FPS]
    python tools/lay_piece.py edits/piece-v7.json edits/sound-v8.json

In: a spec (JSON) that names the piece, its beat as tools/pulse.py read it, and the stretches to take:
  {"version": 7, "note": "...", "source": "piece.mp3", "period": 0.6521, "first": 0.080,
   "spans": [{"film": 0, "piece": 0, "beats": 16, "gain": 1.0, "wet": false, "shift": 0.0,
              "fade_in": 0.006, "fade_out": 0.012}, ...],
   "extra": [ ...layers of tools/sound.py laid on top... ], "room": {...}, "peak_db": -1.0, "fade_out": 0.4}
  period, first   seconds of one beat of the piece and of its first beat
  film, piece     the beat of the film the stretch goes on, and the beat of the piece it starts from
  beats           how many beats the stretch lasts
  shift           seconds by which the beats of this part of the piece lie off the line of the whole piece
The film's beat is --film-beat frames at --fps (16 frames at 25 a second unless given).

Out: OUT_SCORE.json (it must not exist yet): one "span" layer per stretch, tuned by the semitones that make a
beat of the piece as long as a beat of the film, then the extra layers. A stretch starts a few thousandths of a
second before its first beat, so that the stroke on the beat is whole, and overlaps the stretch before it by the
length of its fade. Build the sound with tools/sound.py.

The specs of this film's scores are kept beside them: edits/piece-v6-a.json, -b and -c gave
edits/sound-v6-a.json, -b and -c, and edits/piece-v7.json gave edits/sound-v7.json.
"""
import argparse
import json
import math
import pathlib

FILM_BEAT = 16 / 25                      # seconds: 16 frames at 25 a second, the default beat of the film
LEAD, CROSS = 0.008, 0.012               # seconds of the piece: taken before the first beat; faded over at a join


def score(spec, film_beat=FILM_BEAT):
    period, first = spec["period"], spec["first"]
    tune = 12 * math.log2(period / film_beat)
    speed = 2 ** (tune / 12)
    layers = []
    for s in spec["spans"]:
        lead = 0.0 if s["film"] == 0 else LEAD               # nothing can be laid before the first frame of the film
        start = first + s["piece"] * period + s.get("shift", 0.0) - lead
        if start < 0:
            lead, start = lead + start, 0.0                  # the piece may begin on its first beat
        length = s["beats"] * period + lead + CROSS
        layers.append({"kind": "span", "source": spec["source"], "tune": round(tune, 4), "start": round(start, 4),
                       "length": round(length, 4), "beats": [round(s["film"] - lead / speed / film_beat, 5)],
                       "gain": s.get("gain", 1.0), "fade": [s.get("fade_in", 0.006), s.get("fade_out", CROSS)],
                       **({} if s.get("wet") else {"dry": True})})
    layers += spec.get("extra", [])
    return {"version": spec["version"], "note": spec["note"], "room": spec.get("room", {"seconds": 1.6, "wet": 0.15}),
            "peak_db": spec.get("peak_db", -1.0), "fade_out": spec.get("fade_out", 0.0), "layers": layers}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", help="spec JSON")
    ap.add_argument("out", help="score JSON to write (must not exist)")
    ap.add_argument("--film-beat", type=float, default=16, help="frames in one beat of the film (default 16)")
    ap.add_argument("--fps", type=float, default=25, help="frames a second of the film (default 25)")
    a = ap.parse_args(argv)
    spec = json.loads(pathlib.Path(a.spec).read_text(encoding="utf-8"))
    out = pathlib.Path(a.out)
    if out.exists():
        raise SystemExit(f"{out} exists")
    made = score(spec, a.film_beat / a.fps)
    out.write_text(json.dumps(made, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{out.name}: tune {made['layers'][0]['tune']:+.4f} semitones, {len(made['layers'])} layers")


if __name__ == "__main__":
    main()
