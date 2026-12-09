"""What moves inside each shot of a film, and how: slide, turn, push in, above and below the middle line.

    python tools/flow_sheet.py FILM.mp4 SHOTS.json OUT_PREFIX [--gap 6]
    python tools/flow_sheet.py renders/reference.mp4 reference-shots.json flow/reference

Use it to measure how the shots of a reference film move (stage "measure the reference"), and to check that
your own film moves the same way.

In: a film (anything ffmpeg reads) and its shots, as JSON: a list of [start_frame, end_frame) pairs, or of
objects with "start_frame" / "end_frame", or an edit list with "shots" holding "frames".

How: for every shot two frames --gap frames apart round its middle are compared patch by patch (phase
correlation of 96-pixel patches at 480 wide), separately above and below the middle line, and a slide + turn +
zoom is fitted to the patch moves, dropping outliers. Rates are per second, lengths in pixels of a 1920-wide
picture.

Out: OUT_PREFIX.json ({"film", "fps", "shots": [{"shot", "start", "frames", "compared", "above", "below", "all",
"patch_speed_px_s"}]}) and OUT_PREFIX-1.jpg, -2.jpg, ... (the middle frame of each shot with the patch moves
drawn four times longer, 24 shots a sheet). It stops if OUT_PREFIX.json exists. One line per shot is printed.
"""
import argparse
import json
import math
import pathlib

import numpy as np
from PIL import Image, ImageDraw

from frames import iter_frames, probe

W = 480
PATCH, STEP = 96, 48


def gray(f):
    return f.astype(np.float32).mean(axis=2)


_win = None


def shift_between(a, b):
    """(dx, dy, confidence): how far the content of patch a has moved to get to patch b."""
    global _win
    if _win is None:
        h = np.hanning(PATCH).astype(np.float32)
        _win = np.outer(h, h)
    a = (a - a.mean()) * _win
    b = (b - b.mean()) * _win
    if a.std() < 1.0 or b.std() < 1.0:
        return 0.0, 0.0, 0.0
    A, B = np.fft.rfft2(a), np.fft.rfft2(b)
    R = B * np.conj(A)
    R /= np.abs(R) + 1e-6
    r = np.fft.irfft2(R, s=a.shape)
    iy, ix = np.unravel_index(int(np.argmax(r)), r.shape)
    peak = float(r[iy, ix])

    def sub(v_m, v_0, v_p):
        den = v_m - 2 * v_0 + v_p
        return 0.0 if den == 0 else 0.5 * (v_m - v_p) / den

    n = PATCH
    oy = sub(r[(iy - 1) % n, ix], r[iy, ix], r[(iy + 1) % n, ix])
    ox = sub(r[iy, (ix - 1) % n], r[iy, ix], r[iy, (ix + 1) % n])
    dy = iy + oy
    dx = ix + ox
    if dy > n / 2:
        dy -= n
    if dx > n / 2:
        dx -= n
    conf = peak / (float(np.abs(r).mean()) * 20 + 1e-6)
    return float(dx), float(dy), conf


def patches(h, w):
    for y in range(0, h - PATCH + 1, STEP):
        for x in range(0, w - PATCH + 1, STEP):
            yield x, y


def fit(points, moves, weights):
    """slide (tx, ty), turn (degrees), zoom (ratio) that best explain the moves of the points (centre = 0, 0)."""
    P = np.asarray(points, np.float64)
    V = np.asarray(moves, np.float64)
    wts = np.asarray(weights, np.float64)
    keep = wts > 0
    sol = None
    for _ in range(3):
        if keep.sum() < 4:
            return None
        rows, rhs, ww = [], [], []
        for (px, py), (vx, vy), wt, k in zip(P, V, wts, keep):
            if not k:
                continue
            rows.append([1, 0, px, -py]); rhs.append(vx); ww.append(wt)
            rows.append([0, 1, py, px]); rhs.append(vy); ww.append(wt)
        A = np.asarray(rows) * np.sqrt(np.asarray(ww))[:, None]
        y = np.asarray(rhs) * np.sqrt(np.asarray(ww))
        sol, *_ = np.linalg.lstsq(A, y, rcond=None)
        tx, ty, a, b = sol
        pred = np.stack([tx + a * P[:, 0] - b * P[:, 1], ty + b * P[:, 0] + a * P[:, 1]], axis=1)
        res = np.hypot(*(V - pred).T)
        med = np.median(res[keep])
        keep = keep & (res <= max(0.6, 2.5 * med))
    tx, ty, a, b = sol
    return {"tx": tx, "ty": ty, "turn_deg": math.degrees(math.atan2(b, 1 + a)), "zoom": math.hypot(1 + a, b),
            "used": int(keep.sum()), "a": a, "b": b}


def read_shots(path, total):
    d = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if isinstance(d, dict) and "shots" in d:
        d = d["shots"]
    out, f = [], 0
    for s in d:
        if isinstance(s, (list, tuple)):
            out.append((int(s[0]), int(s[1])))
        elif "start_frame" in s:
            out.append((int(s["start_frame"]), int(s["end_frame"])))
        else:
            out.append((f, f + int(s["frames"])))
            f += int(s["frames"])
    return [(a, min(b, total)) for a, b in out if a < total]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("film", help="video file")
    ap.add_argument("shots", help="JSON list of shots, or an edit list")
    ap.add_argument("prefix", help="OUT_PREFIX: writes OUT_PREFIX.json and OUT_PREFIX-N.jpg")
    ap.add_argument("--gap", type=int, default=6, help="frames between the two frames compared (default 6)")
    a = ap.parse_args(argv)
    film, shots_path, prefix, gap = a.film, a.shots, a.prefix, a.gap
    if pathlib.Path(prefix + ".json").exists():
        raise SystemExit(f"{prefix}.json exists")
    info = probe(film)
    frames = [gray(f) for f in iter_frames(film, width=W)]
    colour = {}
    shots = read_shots(shots_path, len(frames))
    want = set()
    plan = []
    for a, b in shots:
        n = b - a
        g = min(gap, max(1, n - 3))
        f0 = a + max(1, (n - g) // 2)
        f1 = min(b - 1, f0 + g)
        plan.append((a, b, f0, f1))
        want.add((f0 + f1) // 2)
    for i, f in enumerate(iter_frames(film, width=W)):
        if i in want:
            colour[i] = f.copy()
    h, w = frames[0].shape                   # a film narrower than W is read at its own width
    fps = info["fps"]
    k = 1920.0 / w
    result, tiles = [], []
    for idx, (a, b, f0, f1) in enumerate(plan):
        A, B = frames[f0], frames[f1]
        dt = (f1 - f0) / fps
        pts, mv, wt, where = [], [], [], []
        for x, y in patches(h, w):
            dx, dy, c = shift_between(A[y:y + PATCH, x:x + PATCH], B[y:y + PATCH, x:x + PATCH])
            cx, cy = x + PATCH / 2 - w / 2, y + PATCH / 2 - h / 2
            pts.append((cx, cy)); mv.append((dx, dy)); wt.append(c if c > 1.0 else 0.0)
            where.append("below" if cy > 0 else "above")
        row = {"shot": idx + 1, "start": a, "frames": b - a, "compared": [f0, f1]}
        for part in ("above", "below", "all"):
            sel = [i for i, wv in enumerate(where) if part == "all" or wv == part]
            r = fit([pts[i] for i in sel], [mv[i] for i in sel], [wt[i] for i in sel])
            if r is None:
                row[part] = None
                continue
            row[part] = {"slide_x_px_s": r["tx"] * k / dt, "slide_y_px_s": r["ty"] * k / dt,
                         "turn_deg_s": r["turn_deg"] / dt, "zoom_pct_s": (r["zoom"] - 1) * 100 / dt, "patches": r["used"]}
            # where the turn is centred, if there is one (pixels of the 1920 picture, origin at the picture's centre)
            if abs(r["turn_deg"]) > 0.02:
                M = np.array([[r["a"], -r["b"]], [r["b"], r["a"]]])
                try:
                    c = -np.linalg.solve(M, np.array([r["tx"], r["ty"]]))
                    row[part]["centre_px"] = [float(c[0] * k), float(c[1] * k)]
                except np.linalg.LinAlgError:
                    pass
        speeds = [math.hypot(dx, dy) * k / dt for (dx, dy), w_ in zip(mv, wt) if w_ > 0]
        row["patch_speed_px_s"] = {"median": float(np.median(speeds)) if speeds else None,
                                   "p90": float(np.percentile(speeds, 90)) if speeds else None,
                                   "moving_share": float(np.mean([s > 12 for s in speeds])) if speeds else None}
        result.append(row)
        mid = (f0 + f1) // 2
        im = Image.fromarray(colour[mid]).convert("RGB")
        dr = ImageDraw.Draw(im)
        for (cx, cy), (dx, dy), w_ in zip(pts, mv, wt):
            if w_ <= 0:
                continue
            x0, y0 = cx + w / 2, cy + h / 2
            dr.line([x0, y0, x0 + dx * 4, y0 + dy * 4], fill=(255, 255, 0), width=2)
            dr.ellipse([x0 - 2, y0 - 2, x0 + 2, y0 + 2], fill=(255, 0, 0))
        dr.text((6, 4), f"{idx + 1}", fill=(255, 255, 255))
        tiles.append(im)
    pathlib.Path(prefix + ".json").write_text(json.dumps({"film": pathlib.Path(film).name, "fps": fps, "shots": result},
                                                        indent=1), encoding="utf-8")
    cols, per = 4, 24
    for n in range(0, len(tiles), per):
        part = tiles[n:n + per]
        rows_n = (len(part) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * w, rows_n * h))
        for i, t in enumerate(part):
            sheet.paste(t, ((i % cols) * w, (i // cols) * h))
        sheet.save(f"{prefix}-{n // per + 1}.jpg", quality=88)
    for r in result:
        def s(p):
            v = r[p]
            if not v:
                return "   --"
            return f"x{v['slide_x_px_s']:+7.1f} y{v['slide_y_px_s']:+6.1f} turn{v['turn_deg_s']:+6.2f} zoom{v['zoom_pct_s']:+6.2f}"
        ps = r["patch_speed_px_s"]
        print(f"{r['shot']:2d} len{r['frames']:3d} | above {s('above')} | below {s('below')} | "
              f"med {ps['median'] or 0:6.1f} p90 {ps['p90'] or 0:6.1f} moving {100 * (ps['moving_share'] or 0):3.0f}%")


if __name__ == "__main__":
    main()
