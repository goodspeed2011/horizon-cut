"""How much a clip moves and how much fine detail it keeps, next to its start frame.

    PYTHONPATH=tools python tools/gauges/measure_clip.py START.png CLIP.mp4 [CLIP.mp4 ...]

Run from the repository root with tools on PYTHONPATH. Written for the wafer shot, on which other video models
were tried. The measures: movement at 480 wide (mean change, share of pixels that moved more than 12 levels by
the middle frame), fine detail as the variance of a Laplacian over the grid of dies (BOX below is that part of
the wafer shot), the clip enlarged to 1920 x 1080 first. Nothing is written.
"""
import sys

import numpy as np
from PIL import Image

from frames import iter_frames, probe

BOX = (480, 560, 1440, 1000)          # the grid of dies below the arc, in 1920 x 1080


def lap_var(img):
    g = img.astype(np.float32).mean(axis=2)
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(lap.var())


def crop(a):
    return a[BOX[1]:BOX[3], BOX[0]:BOX[2]]


def full(img):
    if img.shape[1] == 1920:
        return img
    return np.asarray(Image.fromarray(img).resize((1920, 1080), Image.LANCZOS))


def main():
    start = np.asarray(Image.open(sys.argv[1]).convert("RGB"))
    ref = lap_var(crop(start))
    print(f"start frame: fine detail {ref:.0f}")
    for path in sys.argv[2:]:
        name = path.split("/")[-1]
        info = probe(path)
        small = [f.astype(np.float32) for f in iter_frames(path, width=480)]
        k = len(small)
        step = [float(np.abs(b - a).mean()) for a, b in zip(small[:-1], small[1:])]
        from_first = [float(np.abs(f - small[0]).mean()) for f in small]
        mid = np.abs(small[k // 2] - small[0]).max(axis=2)
        last = np.abs(small[-1] - small[0]).max(axis=2)
        print(f"{name}: {info['width']}x{info['height']} {k} frames, {info.get('fps')} fps, {info.get('duration')} s")
        print("  frame-to-frame mean change: avg %.2f  max %.2f" % (np.mean(step), np.max(step)))
        print("  change from first frame: quarter %.2f  middle %.2f  three-quarter %.2f  last %.2f" % (
            from_first[k // 4], from_first[k // 2], from_first[3 * k // 4], from_first[-1]))
        print("  share of picture changed: by the middle frame %.1f%%  by the last %.1f%%" % (
            100 * (mid > 12).mean(), 100 * (last > 12).mean()))
        want = {0: "first", k // 2: "middle", k - 1: "last"}
        detail = []
        for i, f in enumerate(iter_frames(path)):
            if i in want:
                v = lap_var(crop(full(f)))
                detail.append(f"{want[i]} {100 * v / ref:.0f}%")
        print("  fine detail of the die grid against the start frame: " + "  ".join(detail))


if __name__ == "__main__":
    main()
