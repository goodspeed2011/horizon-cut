"""How much a generated clip moves, and how much fine detail it keeps next to its start frame.

    python tools/measure_clip.py START.png CLIP.mp4 [CLIP.mp4 ...] [--box X0 Y0 X1 Y1] [--size W H]
    python tools/measure_clip.py media/start-frames/h03-wafer.png media/video-raw/h03-wafer-*.mp4 --box 480 560 1440 1000

Use it to compare video models (or takes) on one shot: a model that smears texture or barely moves shows here.

In: the start frame the clips were made from, and one or more clips (anything ffmpeg reads).
--box is the part of the picture that fine detail is read from, in pixels of the --size frame (default
1920 x 1080); without it the whole frame is used. Pick a region with fine regular texture. In this film the
example above was the grid of dies below the arc of the wafer shot.

Out: printed only, nothing is written. Per clip: size, frames, rate; movement read at 480 wide (mean change frame
to frame, mean change from the first frame at a quarter, half, three quarters and the end, share of pixels that
changed by more than 12 levels by the middle and the last frame); fine detail (variance of a Laplacian inside
the box, the frame enlarged to --size first) of the first, middle and last frame as a share of the start frame's.
"""
import argparse
import pathlib

import numpy as np
from PIL import Image

from frames import iter_frames, probe

MOVED = 12          # levels (0-255): a pixel that changed more than this has moved


def lap_var(img):
    """Variance of a 4-neighbour Laplacian of the grey picture: higher means more fine detail."""
    g = img.astype(np.float32)
    if g.ndim == 3:
        g = g.mean(axis=2)
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(lap.var())


def crop(a, box):
    if box is None:
        return a
    x0, y0, x1, y1 = box
    return a[y0:y1, x0:x1]


def to_size(img, size):
    if (img.shape[1], img.shape[0]) == tuple(size):
        return img
    return np.asarray(Image.fromarray(img).resize(tuple(size), Image.LANCZOS))


def motion(small):
    """Movement numbers of a list of frames (float arrays of one size)."""
    k = len(small)
    step = [float(np.abs(b - a).mean()) for a, b in zip(small[:-1], small[1:])] or [0.0]
    from_first = [float(np.abs(f - small[0]).mean()) for f in small]
    mid = np.abs(small[k // 2] - small[0]).max(axis=2)
    last = np.abs(small[-1] - small[0]).max(axis=2)
    return {"frames": k, "step_mean": float(np.mean(step)), "step_max": float(np.max(step)),
            "from_first": [from_first[k // 4], from_first[k // 2], from_first[3 * k // 4], from_first[-1]],
            "moved_share_middle": float((mid > MOVED).mean()), "moved_share_last": float((last > MOVED).mean())}


def detail(frames, k, ref, box, size):
    """{"first", "middle", "last": fine detail as a share of ref}, from an iterable of k full frames.
    Frames are read one at a time, so a long clip is never held in memory."""
    want = {0: "first", k // 2: "middle", k - 1: "last"}
    out = {}
    for i, f in enumerate(frames):
        if i in want:
            out[want[i]] = lap_var(crop(to_size(f, size), box)) / ref
    return {name: out[name] for name in ("first", "middle", "last") if name in out}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("start", help="start frame (picture)")
    ap.add_argument("clips", nargs="+", help="clips made from it")
    ap.add_argument("--box", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"),
                    help="region to read fine detail from, in pixels of the --size frame (default: whole frame)")
    ap.add_argument("--size", type=int, nargs=2, metavar=("W", "H"), default=[1920, 1080],
                    help="frame size the detail is read at (default 1920 1080)")
    a = ap.parse_args(argv)
    start = to_size(np.asarray(Image.open(a.start).convert("RGB")), a.size)
    ref = lap_var(crop(start, a.box))
    print(f"start frame: fine detail {ref:.0f}")
    for path in a.clips:
        info = probe(path)
        m = motion([f.astype(np.float32) for f in iter_frames(path, width=480)])
        d = detail(iter_frames(path), m["frames"], ref, a.box, a.size)
        print(f"{pathlib.Path(path).name}: {info['width']}x{info['height']} {m['frames']} frames, "
              f"{info['fps']:g} fps")
        print("  frame-to-frame mean change: avg %.2f  max %.2f" % (m["step_mean"], m["step_max"]))
        print("  change from first frame: quarter %.2f  middle %.2f  three-quarter %.2f  last %.2f" % tuple(m["from_first"]))
        print("  share of picture changed: by the middle frame %.1f%%  by the last %.1f%%" % (
            100 * m["moved_share_middle"], 100 * m["moved_share_last"]))
        print("  fine detail in the box against the start frame: "
              + "  ".join(f"{k} {100 * v:.0f}%" for k, v in d.items()))


if __name__ == "__main__":
    main()
