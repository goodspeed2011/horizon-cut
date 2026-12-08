"""Follow the arc through every frame of a clip and print where its top sits, in pixels of a 1080-high frame.

    PYTHONPATH=tools python tools/gauges/track_clip.py CLIP.mp4 [CLIP.mp4 ...] [--json OUT.json]

Run from the repository root with tools on PYTHONPATH: it uses tools/arc.py and tools/frames.py.
"""
import json
import sys

from arc import find_arc, track_arc
from frames import iter_frames, probe


def track(path):
    info = probe(path)
    ys, xs, rs = [], [], []
    arc = None
    for img in iter_frames(path):
        h = img.shape[0]
        arc = find_arc(img) if arc is None else track_arc(img, arc)
        if arc is None:
            ys.append(None); xs.append(None); rs.append(None)
            continue
        ys.append(arc.height_share(h) * 1080.0)
        xs.append((arc.x0 if arc.top_x is None else arc.top_x) / img.shape[1])
        rs.append(arc.r / img.shape[1])
    return info, ys, xs, rs


def main():
    args = sys.argv[1:]
    out = None
    if "--json" in args:
        i = args.index("--json")
        out = args[i + 1]
        args = args[:i] + args[i + 2:]
    result = {}
    for path in args:
        info, ys, xs, rs = track(path)
        good = [y for y in ys if y is not None]
        name = path.split("/")[-1]
        result[name] = {"width": info["width"], "height": info["height"], "fps": info.get("fps"),
                        "frames": len(ys), "y_top_1080": ys, "x_top_share": xs, "r_share": rs}
        if not good:
            print(f"{name}: no arc found")
            continue
        step = max(1, len(ys) // 12)
        sample = " ".join("--" if y is None else f"{y:.1f}" for y in ys[::step])
        print(f"{name}: {info['width']}x{info['height']} {len(ys)} frames")
        print(f"  top y (1080 scale) first {good[0]:.1f}  last {good[-1]:.1f}  min {min(good):.1f}  max {max(good):.1f}"
              f"  range {max(good) - min(good):.1f}  last-first {good[-1] - good[0]:+.1f}")
        print(f"  radius/width first {rs[0]:.3f} last {rs[-1]:.3f}")
        print(f"  every {step}th frame: {sample}")
    if out:
        with open(out, "w") as f:
            json.dump(result, f)


if __name__ == "__main__":
    main()
