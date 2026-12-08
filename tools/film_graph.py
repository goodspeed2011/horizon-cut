"""Write the filter graphs that turn the raw clips into the film, for PostLumina `expression` jobs.

    python tools/film_graph.py edits/cut-v3.json --titles --grain 8 > film-graph.json

The edit list names, for every shot, its clip, the first clip frame used ("from") and its length in frames.
The film is put together in three steps, and this tool writes the graphs for the first and the last:

1. The shots. One job takes all of them: its graph ("filters" under "shots") takes a run of frames from a clip
   and plays it frame for frame at the rate of the film (the clips are made at 24 frames a second and the film
   runs at 25, so nothing is blended or dropped). Every clip is an item of the job and brings its own numbers
   ("params": where its run starts and ends, and its crop if it has one), which go into the job as
   items[].params.
2. PostLumina's `join` puts the shots end to end with hard cuts.
3. One job lays the lettering layer (tools/titles.py) over the joined film and puts grain over everything,
   lettering included ("finish"). The sound is added in the same job.

A shot may carry "crop": {"w", "h", "x", "y"}: that part of its clip is taken and enlarged to the frame, which
puts an arc that sits off the line back on it (tools/clip_window.py --relock works it out).

With "loop": {"frames": n} in the edit list, the last n frames of the last shot dissolve into the n clip frames
that come just before the first shot's first frame, so the end of the film runs into its beginning. The last
shot then has a graph and a job of its own ("last"), which reads a second clip, named "tail" in the graph.

A shot may carry "grade": {"lift", "colour", "edges"}. "lift" above 1 raises the middle tones and below 1
lowers them, while black and white stay where they are; "colour" is the saturation; "edges" darkens the picture
away from its middle, where the top of the arc is (0 for none, about 0.6 for a strong fall-off). A film whose
shots are all about equally bright cuts softly, and a busy background takes the eye off the arc.

A shot may carry "push": {"per_second": 0.08}: the picture grows by that share every second about the middle
of the frame ("x" and "y", shares of the frame, name another point), so the arc comes closer while its top
stays on the line. Such a shot has a graph and a job of its own ("own"), because its numbers are written into
the graph. If the first shot is pushed and the film loops, the frames the end dissolves into are pushed too,
and the first shot goes on from where they stop.

"push" may also carry "from": the size the picture has at the first frame of the shot (1 if left out).

A shot may carry "turn": {"per_second": 80, "circle": [x0, y0, r]}: what lies under the arc turns about the
centre of the arc's circle while everything above it holds still. A circle turned about its own centre stays
where it is, so the outline does not move by a pixel and the surface slides along it, like the ground of a
turning globe. "per_second" is the speed of the surface at the top of the arc in pixels of the frame a second,
to the right (negative: to the left). "circle" is the circle of the outline as tools/arc.py reads it in the
frames the shot uses, after its crop: the top point and the radius, in pixels of the frame. The turning part
ends "inset" pixels inside the outline (8) and is blended in over "feather" pixels (10). "lead" (0.5) is the
share of the shot that has passed when the picture is as the clip has it: before that it is turned back,
after that on. A turned picture has nothing beyond its own edges, so the shot needs a push whose "from" keeps the
uncovered side out of the frame; the tool says how much if it is too little. Only a clean round thing can turn:
its outline must follow the circle across the whole frame and nothing may cross it. The light on the surface
turns with it, which a slow turn of a second or two does not give away. Like a pushed shot, a turned one has a
graph and a job of its own. The first and the last shot of a film that loops cannot turn.

A job takes a clip only once, so two shots cannot come from the same clip.

The output is JSON: "shots" ("filters", and "items" with "id", "clip" and "params" per shot), "own" (a list of
"id", "clip" and "filters", one per pushed or turned shot), "last" (None without a loop; else "id", "clip",
"filters" and "inputs") and "finish" (the graph of the last step).
"""
import argparse
import json
import math
import pathlib

import numpy as np

END = ",format=pix_fmts=yuv420p[vout]"       # every option is named: the job takes no positional ones


def shot_chain(src, out, start, frames, fps, fit=""):
    return f"[{src}]trim=start_frame={start}:end_frame={start + frames},setpts=expr=N/({fps}*TB),fps=fps={fps}{fit}[{out}]"


def fit(shot, size):
    """What brings a cropped shot back to the frame of the film."""
    w, h = size
    c = shot.get("crop")
    return f",crop=w={c['w']}:h={c['h']}:x={c['x']}:y={c['y']},scale=w={w}:h={h}:flags=lanczos" if c else ""


def grade_numbers(grade):
    """The options of `vignette` and `eq` for a grade. `eq` bends the whole range of the stored numbers, video
    black (16) and white (235) included; its contrast and brightness are set so that those two stay put."""
    lift = grade.get("lift", 1.0)
    lo, hi = (16 / 255) ** lift, (235 / 255) ** lift
    contrast = (hi - lo) / ((235 - 16) / 255)
    return {"vignette.angle": round(grade.get("edges", 0.0), 4), "eq.gamma": round(lift, 4),
            "eq.contrast": round(contrast, 5), "eq.brightness": round(lo - contrast * (16 / 255 - 0.5) - 0.5, 5),
            "eq.saturation": round(grade.get("colour", 1.0), 4)}


def grade(shot):
    """The grade of one shot written out as filters."""
    if not shot.get("grade"):
        return ""
    n = grade_numbers(shot["grade"])
    return (f",vignette=angle={n['vignette.angle']:g},eq=gamma={n['eq.gamma']:g}:contrast={n['eq.contrast']:g}"
            f":brightness={n['eq.brightness']:g}:saturation={n['eq.saturation']:g}")


def enlarge(size):
    """The picture enlarged twice and kept free of colour subsampling: what then moves in it holds still to half
    a pixel of the film."""
    w, h = size
    return f",format=pix_fmts=yuv444p,scale=w={2 * w}:h={2 * h}:flags=lanczos"


def push(shot, size, fps, before=0, enlarged=False):
    """The filters that make the picture grow about a point. `before`: frames of the same move already played.
    `enlarged`: the picture has been enlarged already (by a turn)."""
    p = shot.get("push")
    if not p:
        return ""
    w, h = size
    step = p["per_second"] / fps
    return (("" if enlarged else enlarge(size))
            + f",zoompan=z={p.get('from', 1) + step * before:g}+{step:g}*on:x={p.get('x', 0.5):g}*iw*(1-1/zoom):y={p.get('y', 0.5):g}*ih*(1-1/zoom)"
            f":d=1:s={w}x{h}:fps={fps}")


def geometry(shot, size, fps, frame):
    """The numbers of a turn at a frame of the shot, in the picture enlarged twice, counted from the middle of
    its first pixel: the centre of the circle, the middle of the picture, the angle so far, and how far the
    turned copy is moved so that the centre of the circle stays where it is."""
    w, h = size
    t = shot["turn"]
    x0, y0, r = t["circle"]
    px, py, cx, cy = 2 * x0 + 0.5, 2 * (y0 + r) + 0.5, w - 0.5, h - 0.5
    angle = t["per_second"] / r / fps * (frame - t.get("lead", 0.5) * (shot["frames"] - 1))
    dx, depth = cx - px, py - cy
    return (px, py, cx, cy, angle, (math.cos(angle) - 1) * dx + depth * math.sin(angle),
            dx * math.sin(angle) + depth * (1 - math.cos(angle)))


def bare(shot, size, fps, frame, start):
    """Whether the film would show, at a frame of a turned shot, a place of the turning part that the turned
    picture does not cover. `start`: the size the push begins with. The turned picture is as large as the
    picture and has nothing beyond its edges; the push decides what of it the film shows. What the film shows
    of the turning part is convex and so is what the turned picture covers, so it is enough to walk the edge
    of the one and ask whether every point lies in the other."""
    w, h = size
    t, p = shot["turn"], shot.get("push") or {}
    px, py, cx, cy, angle, tx, ty = geometry(shot, size, fps, frame)
    zoom = start + p.get("per_second", 0) / fps * frame
    left = p.get("x", 0.5) * 2 * w * (1 - 1 / zoom) - 0.5          # what the film shows of the enlarged picture
    top = p.get("y", 0.5) * 2 * h * (1 - 1 / zoom) - 0.5
    right, bottom = left + 2 * w / zoom, top + 2 * h / zoom
    inner = 2 * (t["circle"][2] - t.get("inset", 8))
    xs, ys = np.linspace(left, right, 2 * w), np.linspace(top, bottom, 2 * h)
    around = np.linspace(0, 2 * np.pi, 8192)
    x = np.concatenate([xs, xs, np.full_like(ys, left), np.full_like(ys, right), px + inner * np.sin(around)])
    y = np.concatenate([np.full_like(xs, top), np.full_like(xs, bottom), ys, ys, py - inner * np.cos(around)])
    seen = ((x >= left) & (x <= right) & (y >= top) & (y <= bottom)
            & (np.hypot(x - px, y - py) <= inner * (1 + 1e-12)))
    ux, uy = x[seen] - tx, y[seen] - ty                              # the same places in the turned copy
    sx = cx + math.cos(angle) * (ux - cx) + math.sin(angle) * (uy - cy)   # and where the copy took them from
    sy = cy - math.sin(angle) * (ux - cx) + math.cos(angle) * (uy - cy)
    slack = 1e-6
    held = ((ux >= -0.5 - slack) & (ux <= 2 * w - 0.5 + slack) & (uy >= -0.5 - slack) & (uy <= 2 * h - 0.5 + slack)
            & (sx >= -0.5 - slack) & (sx <= 2 * w - 0.5 + slack) & (sy >= -0.5 - slack) & (sy <= 2 * h - 0.5 + slack))
    return not bool(held.all())


def turn(shot, size, fps):
    """The filters that turn what lies under the arc about the centre of its circle. The picture is enlarged
    twice, a copy is turned about its middle and moved so that the turn is about the centre of the circle, and
    the copy is laid over the picture inside the circle only."""
    t = shot.get("turn")
    if not t:
        return ""
    w, h = size
    frames = range(shot["frames"])
    start = (shot.get("push") or {}).get("from", 1)
    short = next((f for f in frames if bare(shot, size, fps, f, start)), None)
    if short is not None:
        need = next((z / 100 for z in range(100, 301) if not any(bare(shot, size, fps, f, z / 100) for f in frames)), None)
        raise ValueError(f"shot {shot['id']}: at frame {short} the film would show past the edge of the turned picture. "
                         + (f"A push with a \"from\" of {need:.2f} or more keeps the edge out" if need else
                            "No push about this point keeps the edge out with a \"from\" up to 3: turn less, or push about another point"))
    r, speed, lead = t["circle"][2], t["per_second"], t.get("lead", 0.5) * (shot["frames"] - 1)
    px, py, cx, cy = geometry(shot, size, fps, 0)[:4]
    dx, depth = cx - px, py - cy
    angle = f"{speed / r / fps:.6g}*(n-{lead:g})"                 # `rotate` turns clockwise: the top goes right
    inner, soft = 2 * (r - t.get("inset", 8)), 2 * t.get("feather", 10)
    return (enlarge(size) + ",split=outputs=4[a][a2][b][m0]"
            f";[b]rotate=angle='{angle}':fillcolor=black:bilinear=1[r0]"
            f";[a][r0]overlay=x='(cos({angle})-1)*{dx:g}+{depth:g}*sin({angle})'"
            f":y='{dx:g}*sin({angle})+{depth:g}*(1-cos({angle}))':format=yuv444[placed]"
            f";[m0]geq=lum_expr='255*clip(({inner:g}-hypot(X-{px:g},Y-{py:g}))/{soft:g},0,1)'[mask]"
            ";[a2][placed][mask]maskedmerge"
            + ("" if shot.get("push") else f",scale=w={w}:h={h}:flags=lanczos"))


def moves(shot, size, fps, before=0):
    """Turn and push of a shot, in that order: the picture is turned as it was filmed and then enlarged."""
    return turn(shot, size, fps) + push(shot, size, fps, before, enlarged=bool(shot.get("turn")))


def params(shot):
    """The numbers one clip brings to the shared graph, named as PostLumina names them: filter.option."""
    p = {"trim.start_frame": shot["from"], "trim.end_frame": shot["from"] + shot["frames"]}
    p.update({f"crop.{k}": shot["crop"][k] for k in ("w", "h", "x", "y")} if shot.get("crop") else {})
    p.update(grade_numbers(shot["grade"]) if shot.get("grade") else {})
    return p


def shot_jobs(cut):
    fps, shots, size = cut["fps"], cut["shots"], cut["size"]
    for s in shots:
        if "from" not in s:
            raise ValueError(f"shot {s['id']} has no \"from\": the first clip frame it uses")
    loop = (cut.get("loop") or {}).get("frames", 0)
    plain = shots[:-1] if loop else shots
    if loop and (shots[0].get("turn") or shots[-1].get("turn")):
        raise ValueError("the first and the last shot of a film that loops cannot turn: the end dissolves into the "
                         "frames before the beginning, and those would have to turn with it")
    own = [s for s in plain if s.get("push") or s.get("turn")]
    plain = [s for s in plain if s not in own]
    names = [s["clip"] for s in plain]
    twice = sorted({n for n in names if names.count(n) > 1})
    if twice:
        raise ValueError(f"a job takes a clip only once, and more than one shot comes from {', '.join(twice)}")
    w, h = size
    last = None
    if loop:
        first, end = shots[0], shots[-1]
        if first["from"] < loop:
            raise ValueError(f"the loop needs {loop} clip frames before the first shot, which starts at frame {first['from']}")
        last = {"id": end["id"], "clip": end["clip"], "inputs": {"tail": first["clip"]}, "filters": ";".join([
            shot_chain("main", "e", end["from"], end["frames"], fps, fit(end, size) + push(end, size, fps) + grade(end)),
            shot_chain("tail", "tl", first["from"] - loop, loop, fps, fit(first, size) + push(first, size, fps) + grade(first)),
            f"[e][tl]xfade=transition=fade:duration={loop / fps:g}:offset={(end['frames'] - loop) / fps:g}" + END])}
    graded = ",vignette=angle=0,eq=gamma=1:contrast=1:brightness=0:saturation=1" if any(s.get("grade") for s in plain) else ""
    return {"filters": shot_chain("main", "vout", 0, 1, fps,
                                  f",crop=w={w}:h={h}:x=0:y=0,scale=w={w}:h={h}:flags=lanczos" + graded + END[:-6]),
            "items": [{"id": s["id"], "clip": s["clip"], "params": params(s)} for s in plain],
            "own": [{"id": s["id"], "clip": s["clip"], "filters": shot_chain(
                "main", "vout", s["from"], s["frames"], fps,
                fit(s, size) + moves(s, size, fps, loop if s is shots[0] else 0) + grade(s) + END[:-6])} for s in own],
            "last": last}


def finish(titles=True, grain=0):
    steps = (["[main][titles]overlay=format=auto:eof_action=pass"] if titles else []) + ([f"noise=c0s={grain}:c0f=t+u"] if grain else [])
    graph = ",".join(steps) if steps else "null"
    return ("" if titles else "[main]") + graph + END


def document(cut, titles=True, grain=0):
    jobs = shot_jobs(cut)
    return {"shots": {"filters": jobs["filters"], "items": jobs["items"]}, "own": jobs["own"], "last": jobs["last"],
            "finish": finish(titles, grain)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cut", type=pathlib.Path)
    ap.add_argument("--titles", action="store_true", help="lay the lettering layer over the film")
    ap.add_argument("--grain", type=int, default=0, help="strength of the grain, 0 for none")
    args = ap.parse_args(argv)
    cut = json.loads(args.cut.read_text(encoding="utf-8"))
    print(json.dumps(document(cut, args.titles, args.grain), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
