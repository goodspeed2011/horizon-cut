"""Follow the arc through every frame of a clip and print where its top sits.

    python tools/track_clip.py CLIP.mp4 [CLIP.mp4 ...] [--json OUT.json] [--scale 1080]
    python tools/track_clip.py media/video-raw/h10-ramyeon-veo-lite.mp4 --json h10-track.json

Use it to see whether a generated clip keeps its arc on the line or lets it drift, before choosing the frames
that go into the film (tools/clip_window.py does the choosing).

In: one or more clips (anything ffmpeg reads). The arc is found in the first frame with tools/arc.py and
followed from frame to frame.

Out: printed per clip: the height of the top of the arc in pixels of a frame --scale pixels high (default 1080),
first, last, lowest, highest, range and drift, the radius as a share of the width, and a sample of a dozen
readings. With --json, OUT.json (it must not exist yet) holds every reading per clip: "y_top_1080" (the
key keeps that name whatever --scale is), "x_top_share" and "r_share" (shares of the width), null where no arc
was found.
"""
import argparse
import json
import pathlib

from arc import find_arc, track_arc
from frames import iter_frames, probe


def track_frames(frames, scale=1080.0):
    """(top heights in pixels of a frame `scale` high, top x as a share of the width, radius as a share of the
    width): one reading per frame, None where no arc was found."""
    ys, xs, rs = [], [], []
    arc = None
    for img in frames:
        h, w = img.shape[:2]
        arc = find_arc(img) if arc is None else track_arc(img, arc)
        if arc is None:
            ys.append(None); xs.append(None); rs.append(None)
            continue
        ys.append(arc.height_share(h) * scale)
        xs.append((arc.x0 if arc.top_x is None else arc.top_x) / w)
        rs.append(arc.r / w)
    return ys, xs, rs


def summary(ys):
    """first, last, min, max, range and last - first of the readings that found an arc; None if none did."""
    good = [y for y in ys if y is not None]
    if not good:
        return None
    return {"first": good[0], "last": good[-1], "min": min(good), "max": max(good),
            "range": max(good) - min(good), "drift": good[-1] - good[0]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--json", dest="out", help="write every reading to this file")
    ap.add_argument("--scale", type=float, default=1080.0, help="frame height the heights are given in (default 1080)")
    a = ap.parse_args(argv)
    if a.out and pathlib.Path(a.out).exists():
        raise SystemExit(f"{a.out} exists")
    result = {}
    for path in a.clips:
        info = probe(path)
        ys, xs, rs = track_frames(iter_frames(path), a.scale)
        name = pathlib.Path(path).name
        result[name] = {"width": info["width"], "height": info["height"], "fps": info.get("fps"),
                        "frames": len(ys), "y_top_1080": ys, "x_top_share": xs, "r_share": rs}
        s = summary(ys)
        if s is None:
            print(f"{name}: no arc found")
            continue
        step = max(1, len(ys) // 12)
        sample = " ".join("--" if y is None else f"{y:.1f}" for y in ys[::step])
        first_r = next(r for r in rs if r is not None)
        last_r = next(r for r in reversed(rs) if r is not None)
        print(f"{name}: {info['width']}x{info['height']} {len(ys)} frames")
        print(f"  top y ({a.scale:.0f} scale) first {s['first']:.1f}  last {s['last']:.1f}  min {s['min']:.1f}  "
              f"max {s['max']:.1f}  range {s['range']:.1f}  last-first {s['drift']:+.1f}")
        print(f"  radius/width first {first_r:.3f} last {last_r:.3f}")
        print(f"  every {step}th frame: {sample}")
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
