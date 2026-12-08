"""How far the picture jumps at every cut of a film, and an order of the shots that makes the jumps larger.

    python tools/cut_contrast.py renders/cut-v3.mp4 edits/cut-v3.json
    python tools/cut_contrast.py renders/cut-v3.mp4 edits/cut-v3.json --arrange --keep 0 1 2 36 37 --write edits/cut-v4.json

Each shot is read as one colour: the mean of its middle frame, in CIE Lab, where equal distances look about
equally different. The jump at a cut is the distance between the colours of the two shots (its lightness part
is printed separately). A film whose neighbouring shots are alike cuts softly however fast it is cut.

`--arrange` looks for a better order. The places keep their lengths, so the cuts stay on the same frames and
nothing that is timed to them (lettering, sound) has to move. A shot only moves to a place of its own length,
or, with `--stretch N`, to one at most N frames longer or shorter; it then takes the length of the place and
its run of clip frames grows or shrinks evenly at both ends. `--keep` names places (counted from 0) whose shots
stay. The search swaps two shots at a time and keeps a swap that raises the score: the sum over all cuts of
the jump, each counted up to `--enough` so that a few huge jumps cannot pay for many small ones. Shots may
carry "kind" in the edit list (a word or a list of words: "food", "craft"); two neighbours that share a kind
cost `--alike` points. `--write` saves the edit list in the new order, under a new name; places named in
"dark_shots" of the lettering follow their shots.

`--colours FILE` reads the colours from a JSON list (L, a, b per shot) and not from the film: for trying an
order on pictures that are not in the film yet.
"""
import argparse
import json
import pathlib
import random
import statistics

import numpy as np

from frames import iter_frames


def lab(rgb):
    """CIE Lab (D65) of sRGB values 0..255; the last axis holds R, G, B."""
    c = np.asarray(rgb, np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz = xyz / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


def middles(shots):
    """The number of the middle frame of every shot; `shots` holds "frames" or "start_frame"/"end_frame"."""
    out, at = [], 0
    for s in shots:
        if "start_frame" in s:
            out.append((s["start_frame"] + s["end_frame"]) // 2)
        else:
            out.append(at + s["frames"] // 2)
            at += s["frames"]
    return out


def shot_colours(film, shots, width=320):
    want = {f: k for k, f in enumerate(middles(shots))}
    out = [None] * len(shots)
    for n, frame in enumerate(iter_frames(str(film), width=width)):
        if n in want:
            out[want[n]] = lab(frame).reshape(-1, 3).mean(axis=0)
    missing = [k for k, c in enumerate(out) if c is None]
    if missing:
        raise SystemExit(f"the film ends before the middle of shot {missing[0]}")
    return np.array(out)


def jumps(colours):
    """(colour distance, lightness difference) at every cut."""
    d = np.diff(np.asarray(colours, np.float64), axis=0)
    return np.sqrt((d ** 2).sum(axis=1)), np.abs(d[:, 0])


def kinds_of(shot):
    k = shot.get("kind", [])
    return {k} if isinstance(k, str) else set(k)


def score(colours, order, enough, kinds=None, alike=0.0):
    c = np.asarray(colours)[order]
    total = float(np.minimum(jumps(c)[0], enough).sum())
    if kinds and alike:
        total -= alike * sum(1 for a, b in zip(order, order[1:]) if kinds[a] & kinds[b])
    return total


def arrange(colours, lengths, keep=(), enough=45.0, rounds=20000, seed=1, stretch=0, kinds=None, alike=0.0):
    """An order of the shots (a list of old places) with larger jumps. A shot goes only to a place whose length
    is within `stretch` frames of its own."""
    rng = random.Random(seed)
    free = [k for k in range(len(lengths)) if k not in set(keep)]
    pairs = [(a, b) for i, a in enumerate(free) for b in free[i + 1:]]
    best, best_score = list(range(len(lengths))), None
    if not pairs:
        return best

    def fits(order, *places):
        return all(abs(lengths[order[p]] - lengths[p]) <= stretch for p in places)

    for start in range(8):                                   # a few starts: one climb can stop on a low hill
        order = list(range(len(lengths)))
        for _ in range(4 * len(pairs) if start else 0):      # every start but the first begins from a shuffle
            a, b = rng.choice(pairs)
            order[a], order[b] = order[b], order[a]
            if not fits(order, a, b):
                order[a], order[b] = order[b], order[a]
        now = score(colours, order, enough, kinds, alike)
        for _ in range(rounds // 8):
            a, b = rng.choice(pairs)
            order[a], order[b] = order[b], order[a]
            new = score(colours, order, enough, kinds, alike) if fits(order, a, b) else None
            if new is not None and new >= now:
                now = new
            else:
                order[a], order[b] = order[b], order[a]
        if best_score is None or now > best_score:
            best, best_score = list(order), now
    return best


def reordered(cut, order):
    """The edit list with its shots in the new order. Every place keeps its length: a shot that comes to a place
    of another length takes that length, and its run of clip frames grows or shrinks evenly at both ends.
    Lettering follows the shots."""
    out = json.loads(json.dumps(cut))
    new_place = {old: new for new, old in enumerate(order)}
    out["shots"] = []
    for new, old in enumerate(order):
        shot = json.loads(json.dumps(cut["shots"][old]))
        length = cut["shots"][new]["frames"]
        if "from" in shot:
            shot["from"] = max(0, shot["from"] + (shot["frames"] - length) // 2)
        shot["frames"] = length
        out["shots"].append(shot)
    dark = (cut.get("lettering") or {}).get("dark_shots")
    if dark is not None:
        out["lettering"]["dark_shots"] = sorted(new_place[k] for k in dark)
    return out


def report(name, colours):
    colour, light = jumps(colours)
    print(f"{name}: {len(colours)} shots; jump at a cut, colour: median {statistics.median(colour):.1f}, smallest "
          f"{colour.min():.1f}; lightness: median {statistics.median(light):.1f}; "
          f"cuts with a colour jump under 15: {int((colour < 15).sum())} of {len(colour)}; "
          f"lightness of the shots spreads {np.std(np.asarray(colours)[:, 0]):.1f}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("film", type=pathlib.Path)
    ap.add_argument("cut", type=pathlib.Path, help="an edit list, or any JSON with the shots of the film")
    ap.add_argument("--arrange", action="store_true")
    ap.add_argument("--keep", type=int, nargs="*", default=[])
    ap.add_argument("--enough", type=float, default=45.0)
    ap.add_argument("--stretch", type=int, default=0, help="frames by which a shot may get longer or shorter")
    ap.add_argument("--alike", type=float, default=0.0, help="what two neighbours of one kind cost")
    ap.add_argument("--colours", type=pathlib.Path, help="read the colours of the shots from this JSON list")
    ap.add_argument("--write", type=pathlib.Path)
    args = ap.parse_args(argv)
    cut = json.loads(args.cut.read_text(encoding="utf-8"))
    shots = cut["shots"] if isinstance(cut, dict) else cut
    colours = np.array(json.loads(args.colours.read_text())) if args.colours else shot_colours(args.film, shots)
    report(args.film.name, colours)
    for k, (s, c) in enumerate(zip(shots, colours)):
        print(f"  {k:2d}  {s.get('id', ''):24s} L {c[0]:5.1f}  a {c[1]:+6.1f}  b {c[2]:+6.1f}")
    if not args.arrange:
        return
    order = arrange(colours, [s["frames"] for s in shots], args.keep, args.enough, stretch=args.stretch,
                    kinds=[kinds_of(s) for s in shots], alike=args.alike)
    together = [f"{shots[a]['id']} / {shots[b]['id']}" for a, b in zip(order, order[1:]) if kinds_of(shots[a]) & kinds_of(shots[b])]
    print(f"  neighbours of one kind: {len(together)}" + (": " + ", ".join(together) if together else ""))
    moved = [f"{shots[old]['id']} {shots[old]['frames']} -> {shots[new]['frames']}" for new, old in enumerate(order)
             if shots[old]["frames"] != shots[new]["frames"]]
    print(f"  shots that change length: {len(moved)}" + (": " + ", ".join(moved) if moved else ""))
    report("arranged", colours[order])
    print("  order: " + " ".join(shots[k].get("id", str(k)) for k in order))
    if args.write:
        if args.write.exists():
            raise SystemExit(f"{args.write} exists; choose a new name")
        args.write.write_text(json.dumps(reordered(cut, order), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {args.write}")


if __name__ == "__main__":
    main()
