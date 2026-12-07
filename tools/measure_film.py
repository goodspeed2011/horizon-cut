"""Measure a film shot by shot.

For every shot: how long it is, how much it moves, and where its arc sits. For every cut: how far the arc
jumps and how much the brightness changes. For the film: the line the arcs share.

    python tools/measure_film.py FILM.mp4 --scenes scenes.json --out film.json --sheet film.png

--scenes is the answer of PostLumina's `scenes` analysis. The cuts are taken from it and checked against the
cuts this script finds on its own; without it, the script's own cuts are used.
--hints is a JSON object keyed by shot number for the shots where the automatic choice of arc is wrong:
    {"11": {"pick": 1}, "23": {"y_range": [0.4, 0.6]}, "37": {"skip": true}}
"""
import argparse
import json
import pathlib
import statistics

import numpy as np

from arc import find_arc, track_arc
from cuts import find_cuts, frame_steps, local_steps, shot_motion, shot_ranges
from frames import iter_frames, probe, scenes_to_cuts

SMALL_WIDTH = 480
STILL_BELOW = 1.0        # a shot whose busiest block changes less than this per frame counts as a still


def frames_to_measure(start, end):
    """First, middle and last frame of a shot, without repeats."""
    last = end - 1
    return sorted({start, (start + last) // 2, last})


def cut_table(shots, luma):
    """One row per cut: the frame, the jump of the line across it, the brightness on both sides."""
    rows = []
    for a, b in zip(shots[:-1], shots[1:]):
        f = b["start_frame"]
        dy = b["arcs"][0]["y_top"] - a["arcs"][-1]["y_top"] if a["arcs"] and b["arcs"] else None
        rows.append({"frame": f, "dy": dy, "luma_before": luma[f - 1], "luma_after": luma[f]})
    return rows


def line_summary(shots):
    """The height the arcs share (median over shots) and how far single shots are from it."""
    ys = [statistics.median(a["y_top"] for a in s["arcs"]) for s in shots if s["arcs"]]
    if not ys:
        return {"y": None, "shots_with_arc": 0, "max_off": None, "typical_off": None}
    y = statistics.median(ys)
    off = [abs(v - y) for v in ys]
    return {"y": y, "shots_with_arc": len(ys), "max_off": max(off), "typical_off": statistics.median(off)}


def _arc_row(arc, frame, w, h):
    """One measured arc. x_top, y_top: the top of the outline, the point the line is about.
    x, y, r: the circle fitted through the whole outline. All as shares of the frame (r of its width)."""
    return {"frame": frame, "x_top": (arc.top_x + 0.5) / w, "y_top": arc.height_share(h),
            "x": (arc.x0 + 0.5) / w, "y": (arc.y0 + 0.5) / h, "r": arc.r / w,
            "score": round(arc.score, 3), "support": round(arc.support, 3)}


def measure(path, given_cuts=None, hints=None):
    hints = hints or {}
    info = probe(path)
    w, h = info["width"], info["height"]
    small = np.stack(list(iter_frames(path, width=SMALL_WIDTH)))
    n = len(small)
    steps, local = frame_steps(small), local_steps(small)
    luma = (small.astype(np.float32) @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean(axis=(1, 2))
    found = find_cuts(steps)
    cuts = given_cuts if given_cuts is not None else found
    ranges = shot_ranges(cuts, n)

    owner = {}
    for i, (a, b) in enumerate(ranges):
        for f in frames_to_measure(a, b):
            owner[f] = i
    kept = {f: fr.copy() for f, fr in enumerate(iter_frames(path)) if f in owner}

    shots = []
    for i, (a, b) in enumerate(ranges):
        hint = hints.get(str(i), {})
        fs = frames_to_measure(a, b)
        arcs = {}
        if not hint.get("skip"):
            mid = fs[len(fs) // 2]
            kw = {k: hint[k] for k in ("y_range", "x_range", "pick") if k in hint}
            first = find_arc(kept[mid], **kw)
            if first is not None:
                arcs[mid] = first
                for f in fs:
                    if f != mid:
                        arcs[f] = track_arc(kept[f], first)
        inner_local = local[a:b - 1]
        shots.append({
            "index": i, "start_frame": a, "end_frame": b, "frames": b - a, "seconds": round((b - a) / info["fps"], 4),
            "motion": round(shot_motion(steps, a, b), 3),
            "motion_local": round(float(np.mean(inner_local)) if len(inner_local) else 0.0, 3),
            "still": bool(len(inner_local) == 0 or float(np.mean(inner_local)) < STILL_BELOW),
            "arcs": [_arc_row(arcs[f], f, w, h) for f in fs if f in arcs],
        })
    return {
        "file": pathlib.Path(path).name, "width": w, "height": h, "fps": info["fps"], "frames": n,
        "cuts": {"used": list(cuts), "found_here": found,
                 "only_given": sorted(set(cuts) - set(found)), "only_found_here": sorted(set(found) - set(cuts))},
        "line": line_summary(shots),
        "shots": shots,
        "cut_table": cut_table(shots, [round(float(v), 2) for v in luma]),
    }, kept


def draw_sheet(result, kept, out, columns=5, tile_width=480):
    """One tile per shot: its middle frame with the fitted arc (green) and the film's line (magenta)."""
    from PIL import Image, ImageDraw
    w, h = result["width"], result["height"]
    tw, th = tile_width, round(tile_width * h / w)
    line = result["line"]["y"]
    shots = result["shots"]
    sheet = Image.new("RGB", (columns * tw, -(-len(shots) // columns) * th))
    for s in shots:
        fs = frames_to_measure(s["start_frame"], s["end_frame"])
        mid = fs[len(fs) // 2]
        tile = Image.fromarray(kept[mid]).resize((tw, th), Image.BILINEAR)
        dr = ImageDraw.Draw(tile)
        if line is not None:
            dr.line([(0, line * th), (tw, line * th)], fill=(255, 0, 255))
        label = f"{s['index']}  {s['frames']}f  {'still' if s['still'] else 'moves'}"
        for a in s["arcs"]:
            if a["frame"] != mid:
                continue
            x0, y0, r = a["x"] * tw, a["y"] * th, a["r"] * tw
            pts = [(x, y0 + r - (r * r - (x - x0) ** 2) ** 0.5) for x in range(tw) if abs(x - x0) < r]
            dr.line(pts, fill=(0, 255, 0))
            dr.line([(a["x_top"] * tw - 6, a["y_top"] * th), (a["x_top"] * tw + 6, a["y_top"] * th)], fill=(255, 255, 255))
            label += f"  y={a['y_top']:.3f}  sup={a['support']:.2f}"
        dr.rectangle([0, 0, tw, 12], fill=(0, 0, 0))
        dr.text((3, 0), label, fill=(255, 255, 0))
        sheet.paste(tile, ((s["index"] % columns) * tw, (s["index"] // columns) * th))
    sheet.save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("film")
    ap.add_argument("--scenes", help="JSON answer of PostLumina's scenes analysis")
    ap.add_argument("--hints", help="JSON file of per-shot hints")
    ap.add_argument("--out", required=True, help="where to write the measurements (JSON)")
    ap.add_argument("--sheet", help="where to write the picture for checking by eye (PNG)")
    args = ap.parse_args()
    for target in (args.out, args.sheet):
        if target and pathlib.Path(target).exists():
            ap.error(f"{target} exists; choose a new name")
    given = None
    if args.scenes:
        doc = json.loads(pathlib.Path(args.scenes).read_text())
        doc = doc.get("document", doc)
        given = scenes_to_cuts(doc["scenes"], probe(args.film)["fps"])
    hints = json.loads(pathlib.Path(args.hints).read_text()) if args.hints else None
    result, kept = measure(args.film, given, hints)
    pathlib.Path(args.out).write_text(json.dumps(result, indent=1) + "\n")
    if args.sheet:
        draw_sheet(result, kept, args.sheet)
    c, line = result["cuts"], result["line"]
    print(f"{result['frames']} frames, {len(result['shots'])} shots; cuts only in the given list: {c['only_given']}, "
          f"only found here: {c['only_found_here']}")
    if line["y"] is not None:
        print(f"line at {line['y']:.4f} of the height; typical distance {line['typical_off']:.4f}, "
              f"largest {line['max_off']:.4f}, over {line['shots_with_arc']} shots")


if __name__ == "__main__":
    main()
