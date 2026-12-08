"""Choose, for every shot, which run of frames of its clip goes into the film.

    python tools/clip_window.py edits/cut-v3.json --clips media/video-raw --model veo-lite
    python tools/clip_window.py edits/cut-v3.json --clips media/video-raw --model veo-lite --write

A clip is a few seconds long and a shot uses a fraction of a second of it. The tool reads where the top of the
arc sits in the frames of the clip and how much the picture changes from frame to frame, then takes the run of
frames in which the arc stays on the line of the film and the most happens. It prints, per shot, the first frame
of the run and what it found wrong, if anything; `--write` puts "clip" and "from" into the edit list.
A run is judged against where the clip has the arc in its own first frames, which are the locked start frame,
so the judgement is about drift and does not depend on which edge the reading follows.
`--relock` reads the arc again in the run that was chosen, at the place the clip really has it, and prints the
crop that would put its top back on the line. Look at the frames before trusting a reading (spray, sparks or a
second edge can mislead it); then name the shots whose crop is right, `--relock h12-car-body h03-wafer`, and the
crop is written into the edit list with `--write`. A shot that already has a "crop" keeps it.

A shot that already has "from" keeps it (set one by hand to overrule the tool); a shot that already names its
"clip" keeps that too, so a second take can be chosen by name.

With "loop" in the edit list, the first shot leaves that many clip frames free before its run, because the end
of the film dissolves into them.
"""
import argparse
import json
import pathlib
import statistics
import subprocess

import numpy as np

from arc import find_arc
from lock import lock_crop

TOLERANCE = 0.006          # how far the arc may sit off the line, as a share of the frame height (6 px at 1080)
NEAR = (0.35, 0.65)        # a clip starts from a locked frame, so its arc is looked for near the line only
SIZE = (960, 540)          # the clip is read at this size
STEP = 2                   # the arc is read on every second frame


def pick(tops, motion, frames, line=0.5, first=0, tolerance=TOLERANCE):
    """(first frame, distance off the line) of the best run of `frames` frames.

    `tops`: height of the arc top per clip frame as a share of the frame height, None where it was not read.
    `motion`: how much each frame differs from the one before. The distance of a run is that of its second
    worst reading, so one misread frame in a run does not count, but a drift does.
    """
    n = len(tops)
    if n - first < frames:
        raise ValueError(f"the clip has {n - first} usable frames, the shot needs {frames} frames")
    runs = []
    for a in range(first, n - frames + 1):
        away = sorted(abs(t - line) for t in tops[a:a + frames] if t is not None)
        off = float("inf") if not away else away[-2] if len(away) >= 3 else away[-1]
        runs.append((a, off, sum(motion[a:a + frames])))
    good = [r for r in runs if r[1] <= tolerance]
    if all(t is None for t in tops):
        good = runs                                    # no arc was read anywhere: only the movement can choose
    if good:
        a, off, _ = max(good, key=lambda r: (r[2], -r[0]))
    else:
        a, off, _ = min(runs, key=lambda r: (r[1], r[0]))
    return a, off


def start_line(tops, readings=3):
    """Where the clip itself has the arc at its start: the median of its first readings, None if it has none.

    The first frame of a clip is the locked start frame, so this is the line the clip was made on. Reading a
    run against it shows how far the picture has drifted, whatever edge the reading happens to follow.
    """
    first = [t for t in tops if t is not None][:readings]
    return statistics.median(first) if first else None


def run_top(frames, start, count, step=STEP):
    """(x, y) of the arc top in a run of frames, as shares of the frame: the middle reading. None if never read."""
    h, w = frames.shape[1:3]
    found = [a for a in (read_arc(frames[k]) for k in range(start, min(start + count, len(frames)), step))
             if a is not None]
    if not found:
        return None
    return (statistics.median(((a.x0 if a.top_x is None else a.top_x) + 0.5) / w for a in found),
            statistics.median(a.height_share(h) for a in found))


def relock(top, size, line=0.5, centre=0.5, tolerance=TOLERANCE):
    """The crop of a clip that puts an arc top read at `top` back on the line; None when it sits there already.

    The model that makes a clip does not always leave the arc where the start frame had it, and the lock of a
    start frame can sit on another edge than the one the eye follows. Only the height is corrected and the crop
    stays in the middle: a flat arc has no sharp top to read, and the reference film itself has its arc tops
    anywhere between 43 % and 55 % of the width.
    """
    y = top[1]
    if abs(y - line) <= tolerance:
        return None
    w, h = size
    c = lock_crop(centre * w - 0.5, y * h - 0.5, w, h, w, h, line, centre)
    return {"w": c.w, "h": c.h, "x": c.x, "y": c.y}


def read_arc(frame):
    """The arc of one clip frame, looked for near the line; None when none is found there."""
    arc = find_arc(frame, y_range=NEAR)
    if arc is None or not NEAR[0] <= arc.height_share(frame.shape[0]) <= NEAR[1]:
        return None                    # an outline that only passes through the band has its top elsewhere
    return arc


def read_clip(path, size=SIZE):
    w, h = size
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def measure(frames, step=STEP):
    """(tops, motion) of a clip: the arc top on every `step`-th frame, the change of every frame."""
    h = frames.shape[1]
    tops = [None] * len(frames)
    for k in range(0, len(frames), step):
        arc = read_arc(frames[k])
        if arc is not None:
            tops[k] = arc.height_share(h)
    small = frames[:, ::4, ::4].astype(np.int16)
    motion = [0.0] + [float(np.abs(small[k] - small[k - 1]).mean()) for k in range(1, len(frames))]
    return tops, motion


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cut", type=pathlib.Path)
    ap.add_argument("--clips", type=pathlib.Path, required=True)
    ap.add_argument("--model", required=True, help="the clips are named <shot id>-<model>.mp4")
    ap.add_argument("--only", nargs="+", help="shot ids to look at")
    ap.add_argument("--relock", nargs="*", metavar="ID", help="read the arc in each chosen run and print the crop "
                    "that puts it back on the line; the crop is taken for the shot ids named here")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    cut = json.loads(args.cut.read_text(encoding="utf-8"))
    loop = (cut.get("loop") or {}).get("frames", 0)
    line = cut.get("line", 0.5)
    for k, shot in enumerate(cut["shots"]):
        if args.only and shot["id"] not in args.only:
            continue
        name = shot.get("clip") or f"{shot['id']}-{args.model}.mp4"
        path = args.clips / name
        if not path.exists():
            print(f"{k:2d} {shot['id']}: no clip {name}")
            continue
        frames = None
        if "from" in shot:
            said = f"{k:2d} {shot['id']}: {name} from {shot['from']} (kept)"
        else:
            frames = read_clip(path)
            tops, motion = measure(frames)
            own = start_line(tops)
            start, off = pick(tops, motion, shot["frames"], line if own is None else own,
                              first=max(2, loop if k == 0 else 0))
            said = f"{k:2d} {shot['id']}: {name} from {start}"
            if off > TOLERANCE:
                said += f"   <-- drifts {off * 1080:.0f} px in the run"
            shot["clip"], shot["from"] = name, start
        if args.relock is not None:
            frames = read_clip(path) if frames is None else frames
            top = run_top(frames, shot["from"], shot["frames"])
            crop = None if top is None else relock(top, cut["size"], line, cut.get("centre", 0.5))
            if top is None:
                said += "   no arc read in the run"
            elif crop is not None:
                said += (f"   arc top read at {top[1]:.3f} of the height: crop {crop['w']}x{crop['h']} at "
                         f"{crop['x']},{crop['y']} (enlarged {cut['size'][0] / crop['w']:.3f}x)")
                if shot["id"] in args.relock and "crop" not in shot:
                    shot["crop"] = crop
                    said += " - taken"
        print(said)
    if args.write:
        args.cut.write_text(json.dumps(cut, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
