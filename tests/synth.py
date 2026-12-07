"""Synthetic frames with a known arc, for the tests."""
import numpy as np


def disc(w=960, h=540, x0=480.0, y0=270.0, r=900.0, fg=(200, 120, 40), bg=(10, 10, 14)):
    """A filled circle whose top point is (x0, y0); everything above its edge is background.

    The edge is anti-aliased over one pixel, so the true boundary is known to sub-pixel precision.
    """
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    dist = np.hypot(xx - x0, yy - (y0 + r)) - r          # negative inside the circle
    a = np.clip(0.5 - dist, 0.0, 1.0)[..., None]
    img = a * np.array(fg, np.float64) + (1.0 - a) * np.array(bg, np.float64)
    return np.rint(img).astype(np.uint8)


def paint_disc(img, x0, y0, r, fg):
    """Draw another filled circle (top point x0, y0) over an existing frame."""
    h, w, _ = img.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    dist = np.hypot(xx - x0, yy - (y0 + r)) - r
    a = np.clip(0.5 - dist, 0.0, 1.0)[..., None]
    out = a * np.array(fg, np.float64) + (1.0 - a) * img.astype(np.float64)
    return np.rint(out).astype(np.uint8)


def blocks(w=960, h=540, size=6, lo=20, hi=230, seed=3):
    """A busy background: random coloured blocks."""
    rng = np.random.default_rng(seed)
    small = rng.integers(lo, hi, size=(h // size + 1, w // size + 1, 3))
    return np.kron(small, np.ones((size, size, 1)))[:h, :w].astype(np.uint8)


def ring(w=960, h=540, x0=480.0, y0=270.0, r=800.0, thick=4.0, fg=(30, 30, 30), bg=(235, 230, 215)):
    """A drawn line: a circle outline `thick` pixels wide whose outer edge has its top at (x0, y0)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    dist = np.hypot(xx - x0, yy - (y0 + r)) - r                 # 0 on the outer edge, negative inside
    a = (np.clip(0.5 - dist, 0, 1) * np.clip(0.5 + dist + thick, 0, 1))[..., None]
    img = a * np.array(fg, np.float64) + (1 - a) * np.array(bg, np.float64)
    return np.rint(img).astype(np.uint8)


def outline(edge_y, w=960, h=540, fg=(60, 150, 60), bg=(235, 228, 205)):
    """A subject whose upper boundary is edge_y(x) (an array of one height per column), background above."""
    yy = np.arange(h, dtype=np.float64)[:, None]
    a = np.clip(yy - np.asarray(edge_y, np.float64)[None, :] + 0.5, 0.0, 1.0)[..., None]
    img = a * np.array(fg, np.float64) + (1.0 - a) * np.array(bg, np.float64)
    return np.rint(img).astype(np.uint8)


def circle_edge(w=960, x0=480.0, y0=270.0, r=900.0):
    """Boundary height per column for a circle with its top at (x0, y0)."""
    u = np.arange(w, dtype=np.float64) - x0
    return y0 + r - np.sqrt(r * r - u * u)


def full_moon(w=960, h=540, cx=480.0, cy=270.0, r=200.0, fg=(235, 230, 215)):
    """A whole bright disc on a black ground."""
    return disc(w, h, cx, cy - r, r, fg=fg, bg=(0, 0, 0))
