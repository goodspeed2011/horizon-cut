"""The geometry of the wordmark 한국, drawn with plain strokes.

Everything is in units with y pointing down. Each syllable sits in a 10 x 10 box and the second box starts at
x = 12.2, so the whole mark is 22.2 x 10 units. The circle of ㅎ is not a stroke: the moon goes there.
"""
import math
from dataclasses import dataclass

from PIL import Image, ImageDraw

STROKE_WIDTH = 0.42
SECOND_BOX = 12.2
MARK_W, MARK_H = SECOND_BOX + 10.0, 10.0
CIRCLE = (3.0, 4.6, 1.55)                       # centre x, centre y, radius of the circle of ㅎ
SUPERSAMPLE = 3


def _shifted(points, dx):
    return tuple((dx + x, y) for x, y in points)


_FIRST = (
    ((2.1, 1.0), (3.9, 1.0)),                                   # tick
    ((0.9, 2.3), (5.1, 2.3)),                                   # bar
    ((7.7, 0.6), (7.7, 6.6)),                                   # ㅏ, the long stroke
    ((7.7, 3.5), (9.3, 3.5)),                                   # ㅏ, the short stroke
    ((1.7, 7.4), (1.7, 9.3), (9.1, 9.3)),                       # ㄴ
)
_SECOND = (
    ((1.6, 1.0), (8.4, 1.0), (8.4, 3.6)),                       # ㄱ
    ((0.7, 5.1), (9.3, 5.1)),                                   # ㅜ, the bar
    ((5.0, 5.1), (5.0, 6.9)),                                   # ㅜ, the stem
    ((1.6, 7.8), (8.4, 7.8), (8.4, 9.7)),                       # ㄱ
)
STROKES = _FIRST + tuple(_shifted(s, SECOND_BOX) for s in _SECOND)


@dataclass(frozen=True)
class Layout:
    strokes: list        # polylines in pixels
    width: float         # stroke width in pixels
    circle: tuple        # centre x, centre y, radius in pixels
    scale: float         # pixels per unit


def layout(size, unit):
    """The mark in pixels, centred in a frame of `size` (w, h). `unit` is the side of one syllable box as a
    share of the frame height."""
    w, h = size
    scale = unit * h / 10.0
    left, top = (w - MARK_W * scale) / 2, (h - MARK_H * scale) / 2
    strokes = [[(left + x * scale, top + y * scale) for x, y in s] for s in STROKES]
    cx, cy, r = CIRCLE
    return Layout(strokes, STROKE_WIDTH * scale, (left + cx * scale, top + cy * scale, r * scale), scale)


def partial(stroke, t):
    """The part of a polyline drawn at progress t (0 to 1, by length), as a list of points."""
    pts = list(stroke)
    total = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    if t >= 1.0:
        return pts
    if t <= 0.0:
        return pts[:1]
    left = t * total
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        seg = math.dist(a, b)
        if left <= seg:
            f = left / seg if seg else 0.0
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            return out
        out.append(b)
        left -= seg
    return out


def stroke_progress(i, n, t, overlap=0.15):
    """Progress of stroke i of n when the whole mark is at t. Strokes take equal time, one after another;
    each starts when the one before is `overlap` (a share of a stroke's time) from done."""
    each = 1.0 / (n - (n - 1) * overlap)
    start = i * each * (1.0 - overlap)
    return min(max((t - start) / each, 0.0), 1.0)


def draw_mark(img, lay, t, colour, overlap=0.15):
    """Draw the mark at draw progress t onto a PIL image and return it. Lines are drawn at 3 times the size
    and scaled down, so they are smooth; caps and joins are round."""
    w, h = img.size
    k = SUPERSAMPLE
    mask = Image.new("L", (w * k, h * k), 0)
    d = ImageDraw.Draw(mask)
    half = lay.width * k / 2
    n = len(lay.strokes)
    for i, s in enumerate(lay.strokes):
        p = stroke_progress(i, n, t, overlap)
        if p <= 0.0:
            continue
        pts = [(x * k, y * k) for x, y in partial(s, p)]
        if len(pts) > 1:
            d.line(pts, fill=255, width=round(half * 2))
        for x, y in pts:
            d.ellipse((x - half, y - half, x + half, y + half), fill=255)
    mask = mask.resize((w, h), Image.BOX)
    img.paste(Image.new("RGB", (w, h), tuple(colour)), (0, 0), mask)
    return img
