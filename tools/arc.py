"""Find the arc in a frame.

Every shot of the film has one convex outline, and the cut only works if the top of that outline sits on the
same line in every shot. This module measures it.

An arc is modelled as the top of a circle: its highest point (x0, y0) and its radius r, in pixels of the frame
that was passed in. Pixel centres are the integer coordinates, so row 0 spans y = -0.5 .. 0.5.

How it works:
  1. shrink the frame to about 480 px wide;
  2. for every pixel, take the mean colour of a few rows below it minus the mean colour of a few rows above;
  3. try a grid of circles. Along a real outline that colour difference points the same way from one column
     to the next, so it survives averaging over a stretch of the circle; inside a busy texture it cancels;
  4. take the winner back to full size, trace the edge column by column, and fit the circle to the trace.
"""
from dataclasses import dataclass

import numpy as np

ANALYSIS_WIDTH = 480
EDGE_CAP = 60.0          # colour distance (0..441) at which an edge counts as fully strong
OUTLINE_SHARE = 0.8      # a candidate this close to the best score may win by being higher up
MIN_SCORE = 0.08         # below this a candidate is noise, not an arc
COLUMN_STEP = 4          # the coarse search looks at every 4th column of the small frame...
STRETCH = 10             # ...and averages the colour difference over stretches of 10 of them
TOP_WINDOW = 0.12        # half-width, as a share of the frame width, of the stretch that defines the top
TOP_REACH_UP = 0.015     # how far above the fitted circle the real edge is looked for, share of the height:
TOP_REACH_DOWN = 0.05    # little above, where a title may sit; more below, where a flattened top lies
MIN_EDGE = 8.0           # colour distance below which a traced point is not an edge at all
SAME_ARC = 0.02          # two candidates closer than this share of the frame height are the same arc


@dataclass(frozen=True)
class Arc:
    x0: float            # highest point, x
    y0: float            # highest point, y
    r: float             # radius
    score: float         # 0..1: how much of the arc lies on a strong edge
    support: float = 0.0 # 0..1: share of the frame width where the traced edge follows the fitted circle
    top_x: float = None  # top of the outline as traced; equals (x0, y0) on a true circle. This is the point
    top_y: float = None  # that is locked to the line: it belongs to the picture, not to the fitted model

    def height_share(self, frame_height):
        """Height of the top of the outline as a share of the frame, 0 at the top edge and 1 at the bottom."""
        return ((self.y0 if self.top_y is None else self.top_y) + 0.5) / frame_height

    def y_at(self, x):
        """Height of the arc at column x (NaN outside the circle)."""
        u = np.asarray(x, np.float64) - self.x0
        k = 1.0 / self.r
        s2 = 1.0 - (k * u) ** 2
        s = np.sqrt(np.maximum(s2, 0.0))
        return np.where(s2 > 0.0, self.y0 + k * u * u / (1.0 + s), np.nan)


def _shrink(img, width=ANALYSIS_WIDTH):
    """Area-average by a whole factor. Returns the small frame and the factor."""
    h, w = img.shape[:2]
    f = max(1, w // width)
    hh, ww = (h // f) * f, (w // f) * f
    small = img[:hh, :ww].astype(np.float32).reshape(hh // f, f, ww // f, f, -1).mean(axis=(1, 3))
    return small, f


def signed_contrast(img, band):
    """For every pixel: mean colour of the `band` rows from it downwards minus that of the `band` rows above.

    H x W x 3. The value at row y belongs to the boundary between rows y-1 and y, that is to y - 0.5.
    """
    f = img.astype(np.float32)
    h = f.shape[0]
    c = np.concatenate([np.zeros((1,) + f.shape[1:], np.float32), np.cumsum(f, axis=0)], axis=0)
    out = np.zeros_like(f)
    ys = np.arange(band, h - band + 1)
    out[ys] = (c[ys + band] - 2.0 * c[ys] + c[ys - band]) / band
    return out


def _coarse(small, y_range, x_range):
    """Grid search over circles on the small frame. Returns rows of (score, x0, y0, r), best first."""
    h, w = small.shape[:2]
    d = signed_contrast(small, 4)
    xs = np.arange(COLUMN_STEP // 2, w, COLUMN_STEP)
    xs = xs[:len(xs) // STRETCH * STRETCH]
    y0s = np.arange(int(y_range[0] * h), int(y_range[1] * h)).astype(np.float32)
    rows = []
    for r in np.geomspace(0.3 * w, 12.0 * w, 32):
        for x0 in np.linspace(x_range[0] * w, x_range[1] * w, 21):
            u = xs - x0
            ok = np.abs(u) < 0.95 * r
            sag = np.zeros(len(xs), np.float32)
            sag[ok] = r - np.sqrt(r * r - u[ok] ** 2)
            yy = y0s[:, None] + sag[None, :] + 0.5           # +0.5: see signed_contrast
            inside = ok[None, :] & (yy < h - 4)
            vals = d[np.clip(np.rint(yy).astype(int), 0, h - 1), xs[None, :]] * inside[..., None]
            n = inside.reshape(len(y0s), -1, STRETCH).sum(axis=2)
            cnt = np.maximum(n, 1)
            mean = vals.reshape(len(y0s), -1, STRETCH, 3).sum(axis=2) / cnt[..., None]
            size = np.sqrt((vals ** 2).sum(axis=2)).reshape(len(y0s), -1, STRETCH).sum(axis=2) / cnt
            together = np.sqrt((mean ** 2).sum(axis=2))      # length of the averaged difference
            agree = together / np.maximum(size, 1e-3)        # 1 when every column changes the same way
            strength = np.minimum(together, EDGE_CAP) / EDGE_CAP * agree
            total = n.sum(axis=1)
            cover = total / len(xs)
            sc = (strength * n).sum(axis=1) / np.maximum(total, 1) * np.sqrt(cover)
            sc[cover < 0.5] = 0.0
            peak = np.flatnonzero((sc[1:-1] >= sc[:-2]) & (sc[1:-1] > sc[2:]) & (sc[1:-1] > MIN_SCORE)) + 1
            for j in peak[np.argsort(-sc[peak])[:6]]:
                rows.append((float(sc[j]), float(x0), float(y0s[j]), float(r)))
    rows.sort(reverse=True)
    return rows


def _distinct(rows, w, h, limit=8):
    """Drop candidates that trace the same curve as a better one.

    Curves are compared over the middle half of the frame: two fits of one outline with different radii
    part ways towards the sides but stay together there.
    """
    xs = np.linspace(0.25 * (w - 1), 0.75 * (w - 1), 13)
    kept, curves = [], []
    for sc, x0, y0, r in rows:
        y = np.nan_to_num(Arc(x0, y0, r, sc).y_at(xs), nan=float(h))
        if all(np.mean(np.abs(y - c)) > SAME_ARC * h for c in curves):
            kept.append((sc, x0, y0, r))
            curves.append(y)
            if len(kept) == limit:
                break
    return kept


def _trace(e, arc, up, down=None):
    """Along the arc, find in every column the row of strongest contrast from `up` rows above the arc to
    `down` rows below it (down = up when left out).

    Returns x, y (sub-pixel) and the contrast there.
    """
    down = up if down is None else down
    h, w = e.shape
    xs = np.arange(w)
    ya = arc.y_at(xs)
    keep = np.isfinite(ya) & (ya > up + 1) & (ya < h - down - 2)
    xs, ya = xs[keep], ya[keep]
    base = np.rint(ya + 0.5).astype(int)
    offs = np.arange(-up, down + 1)
    win = e[base[:, None] + offs[None, :], xs[:, None]]
    j = np.clip(np.argmax(win, axis=1), 1, len(offs) - 2)
    i = np.arange(len(xs))
    a, b, c = win[i, j - 1], win[i, j], win[i, j + 1]
    den = a - 2 * b + c
    sub = np.where(np.abs(den) > 1e-6, 0.5 * (a - c) / np.where(den == 0, 1, den), 0.0)
    y = base + offs[j] + np.clip(sub, -1, 1) - 0.5
    return xs.astype(np.float64), y.astype(np.float64), b.astype(np.float64)


def _fit(x, y, wgt, start, rounds=12):
    """Robust least-squares circle through the traced points, started from `start`.

    Parameters are the top point and the curvature k = 1/r, which stays well behaved for nearly flat arcs.
    """
    scale = max(float(np.ptp(x)), 1.0)
    xn, yn = x / scale, y / scale
    p = np.array([start.x0 / scale, start.y0 / scale, scale / start.r])
    robust = np.ones_like(xn)
    for _ in range(rounds):
        u = xn - p[0]
        s2 = 1.0 - (p[2] * u) ** 2
        ok = s2 > 1e-6
        s = np.sqrt(np.where(ok, s2, 1.0))
        model = p[1] + p[2] * u * u / (1.0 + s)
        res = np.where(ok, yn - model, 0.0)
        jac = np.stack([-(p[2] * u) / s, np.ones_like(u), u * u / (s * (1.0 + s))], axis=1)
        wt = np.where(ok, wgt * robust, 0.0)
        sw = np.sqrt(wt)[:, None]
        step, *_ = np.linalg.lstsq(jac * sw, res * sw[:, 0], rcond=None)
        p = p + step
        p[2] = max(p[2], 1e-4)
        spread = 1.4826 * np.median(np.abs(res[ok] - np.median(res[ok]))) if ok.any() else 0.0
        cut = 4.685 * max(spread, 0.5 / scale)
        robust = np.where(np.abs(res) < cut, (1.0 - (res / cut) ** 2) ** 2, 0.0)
    return p[0] * scale, p[1] * scale, scale / p[2]


def _edge_map(d, arc):
    """Project the signed colour difference on the direction it has along the arc, column by column.

    The result is large where the picture changes the way it does across this arc, and small or negative on
    edges of another colour or the opposite sense (lettering, texture, the far side of a drawn line).
    """
    h, w = d.shape[:2]
    xs = np.arange(w)
    ya = arc.y_at(xs)
    on = np.isfinite(ya) & (ya > 0) & (ya < h - 1)
    along = np.zeros((w, 3), np.float32)
    along[on] = d[np.rint(ya[on] + 0.5).astype(int).clip(0, h - 1), xs[on]]
    half = max(2, round(0.04 * w))
    c = np.concatenate([np.zeros((1, 3), np.float32), np.cumsum(along, axis=0)], axis=0)
    lo, hi = np.clip(xs - half, 0, w), np.clip(xs + half + 1, 0, w)
    local = c[hi] - c[lo]
    # where the arc runs off the real edge there is no local direction: lean on the direction of the whole arc
    local = local + 0.1 * (hi - lo)[:, None] * (along.sum(axis=0) / max(int(on.sum()), 1))[None, :]
    norm = np.sqrt((local ** 2).sum(axis=1, keepdims=True))
    unit = np.where(norm > 1e-6, local / np.maximum(norm, 1e-6), 0.0)
    return np.einsum("ywc,wc->yw", d, unit)


def _parabola(u, y, rounds=4):
    """Robust least-squares y = a + b u + c u^2. Returns (a, b, c)."""
    m = np.stack([np.ones_like(u), u, u * u], axis=1)
    wt = np.ones_like(u)
    coef = np.zeros(3)
    for _ in range(rounds):
        sw = np.sqrt(wt)
        coef, *_ = np.linalg.lstsq(m * sw[:, None], y * sw, rcond=None)
        res = y - m @ coef
        cut = 4.685 * max(1.4826 * np.median(np.abs(res - np.median(res))), 0.5)
        wt = np.where(np.abs(res) < cut, (1.0 - (res / cut) ** 2) ** 2, 0.0)
    return coef


def _local_top(x, y, strength, arc, w):
    """Top of the outline as it was traced, near the top of the fitted circle.

    A parabola is fitted to the trace in a window of +-TOP_WINDOW of the frame width and the window is moved
    onto its vertex. On a circle this is the top of the circle. On an outline that is flatter, lopsided or
    notched it is the top of the real edge, which stays the same point of the picture when the frame is
    cropped; the top of a circle forced through such an outline does not.
    """
    half = TOP_WINDOW * w
    lo, hi = 0.2 * (w - 1), 0.8 * (w - 1)
    cx = min(max(arc.x0, lo), hi)
    good = strength >= MIN_EDGE
    top = None
    for _ in range(6):
        m = good & (np.abs(x - cx) <= half)
        if np.count_nonzero(m) < 0.4 * 2 * half:
            break
        a, b, c = _parabola((x[m] - cx) / half, y[m])
        if c < 0.3:                                   # flat here (under 0.3 px of sag): the level is the top
            top = (cx, a)
            break
        v = -b / (2.0 * c)
        if abs(v) > 1.0:                              # the top is outside the window: move towards it
            nxt = min(max(cx + np.sign(v) * 0.5 * half, lo), hi)
            if nxt == cx:
                break
            cx = nxt
            continue
        top = (cx + v * half, a - b * b / (4.0 * c))
        nxt = min(max(top[0], lo), hi)
        if abs(nxt - cx) < 1.0:
            break
        cx = nxt
    return top if top is not None else (arc.x0, arc.y0)


def _refine(img, start):
    """Fit the arc on the full-size frame, starting from a guess in full-size pixels."""
    h, w = img.shape[:2]
    d = signed_contrast(img, max(2, round(0.008 * h)))
    arc = start
    for half in (max(6, round(0.025 * h)), max(4, round(0.012 * h))):
        x, y, strength = _trace(_edge_map(d, arc), arc, half)
        if len(x) < 20:
            return Arc(arc.x0, arc.y0, arc.r, arc.score, 0.0, arc.x0, arc.y0)
        x0, y0, r = _fit(x, y, np.clip(strength, 0.0, EDGE_CAP), arc)
        arc = Arc(x0, y0, r, start.score)
    x, y, strength = _trace(_edge_map(d, arc), arc, max(4, round(0.012 * h)))
    near = np.abs(y - arc.y_at(x)) <= max(1.5, 0.003 * h)
    support = float(np.count_nonzero(near & (strength >= MIN_EDGE))) / w
    x, y, strength = _trace(_edge_map(d, arc), arc, max(4, round(TOP_REACH_UP * h)), max(8, round(TOP_REACH_DOWN * h)))
    top_x, top_y = _local_top(x, y, strength, arc, w)
    return Arc(arc.x0, arc.y0, arc.r, arc.score, support, float(top_x), float(top_y))


def track_arc(img, previous):
    """The same arc in another frame of the shot, found by fitting again from where it was."""
    return _refine(img, previous)


def find_arcs(img, y_range=(0.15, 0.85), x_range=(0.3, 0.7)):
    """Candidate arcs of a frame (H x W x 3, uint8), best score first, coarse (not yet fitted)."""
    small, f = _shrink(img)
    h, w = small.shape[:2]
    to_full = lambda v: v * f + (f - 1) / 2.0
    return [Arc(to_full(x0), to_full(y0), r * f, sc)
            for sc, x0, y0, r in _distinct(_coarse(small, y_range, x_range), w, h)]


def find_arc(img, y_range=(0.15, 0.85), x_range=(0.3, 0.7), pick=None):
    """The arc of a frame (H x W x 3, uint8), or None if there is none.

    The best-scoring candidate wins, unless another one scores close to it and runs clearly above it across
    the whole middle of the frame: the arc that lines up across a cut is the outline of the subject, not a
    band inside it. `pick` overrides the choice with an index into find_arcs().
    """
    cands = find_arcs(img, y_range, x_range)
    if not cands:
        return None
    if pick is None:
        h, w = img.shape[:2]
        xs = np.linspace(0.25 * (w - 1), 0.75 * (w - 1), 13)
        chosen = cands[0]
        for a in cands[1:]:
            above = chosen.y_at(xs) - a.y_at(xs)             # NaN where either circle ends
            if a.score >= OUTLINE_SHARE * cands[0].score and np.all(above > SAME_ARC * h):
                chosen = a
    else:
        chosen = cands[pick]
    return _refine(img, chosen)
