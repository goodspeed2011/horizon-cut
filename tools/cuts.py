"""Frame-to-frame change: where the cuts are, and how much each shot moves.

This is a second opinion on the cut list that PostLumina's `scenes` analysis gives, and the motion measure for
single shots, which needs to tell a still from a shot where only a little is moving.
"""
import numpy as np

CUT_FLOOR = 8.0      # a cut changes the mean grey level of the frame by at least this much (0..255)
CUT_RATIO = 2.5      # ...and by this many times the change of the quieter side around it
NEIGHBOURS = 3


def frame_steps(frames):
    """steps[i] = mean absolute grey change between frame i and frame i + 1."""
    grey = frames.astype(np.float32).mean(axis=3)
    return np.abs(grey[1:] - grey[:-1]).mean(axis=(1, 2)).astype(np.float64)


def find_cuts(steps):
    """Frame numbers at which a new shot starts.

    A step is a cut when it is large and stands out from the quieter of its two sides. Comparing with the
    quieter side keeps a cut next to a busy shot, and does not split a shot that changes on every frame.
    Steps are judged from the largest down, and a side never reaches past a cut already found, so the first
    frames of a moving shot are compared with that shot and not with the still before it.
    """
    is_cut = np.zeros(len(steps), bool)
    for i in np.argsort(-np.asarray(steps), kind="stable"):
        s = steps[i]
        if s < CUT_FLOOR:
            break
        before, j = [], i - 1
        while j >= 0 and len(before) < NEIGHBOURS and not is_cut[j]:
            before.append(steps[j])
            j -= 1
        after, j = [], i + 1
        while j < len(steps) and len(after) < NEIGHBOURS and not is_cut[j]:
            after.append(steps[j])
            j += 1
        sides = [float(np.median(x)) for x in (before, after) if x]
        if not sides or s > CUT_RATIO * min(sides):
            is_cut[i] = True
    return [int(i) + 1 for i in np.flatnonzero(is_cut)]


def shot_ranges(cuts, n_frames):
    """(first frame, one past the last frame) for every shot."""
    edges = [0, *cuts, n_frames]
    return list(zip(edges[:-1], edges[1:]))


def shot_motion(steps, start, end):
    """Mean frame-to-frame change inside a shot (0 for a still, and for a shot one frame long)."""
    inner = steps[start:end - 1]
    return float(np.mean(inner)) if len(inner) else 0.0


def local_steps(frames, block=30):
    """Like frame_steps, but the largest change found in any block of `block` x `block` pixels.

    A still with a wisp of steam barely changes on average, yet one block of it changes a lot.
    """
    grey = frames.astype(np.float32).mean(axis=3)
    diff = np.abs(grey[1:] - grey[:-1])
    n, h, w = diff.shape
    hh, ww = (h // block) * block, (w // block) * block
    blocks = diff[:, :hh, :ww].reshape(n, hh // block, block, ww // block, block).mean(axis=(2, 4))
    return blocks.max(axis=(1, 2)).astype(np.float64)
