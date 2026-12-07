import math

import numpy as np
import pytest
from PIL import Image

import wordmark
from wordmark import STROKES, STROKE_WIDTH, draw_mark, layout, partial, stroke_progress


def length(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def test_the_mark_has_nine_strokes_in_drawing_order():
    assert len(STROKES) == 9
    assert STROKES[0] == ((2.1, 1.0), (3.9, 1.0))            # the tick over the first syllable comes first
    assert STROKES[-1][-1] == (12.2 + 8.4, 9.7)               # the last foot of the second syllable ends it
    assert STROKE_WIDTH == 0.42


def test_the_second_syllable_is_shifted_by_its_box_offset():
    assert (12.2 + 1.6, 1.0) in STROKES[5]                    # first point of the second syllable's first stroke


def test_the_mark_is_centred_in_the_frame():
    lay = layout((1920, 1080), 0.42)
    xs = [x for s in lay.strokes for x, _ in s]
    ys = [y for s in lay.strokes for _, y in s]
    scale = 0.42 * 1080 / 10
    assert lay.scale == pytest.approx(scale)
    left, top = (1920 - 22.2 * scale) / 2, (1080 - 10 * scale) / 2
    assert min(xs) == pytest.approx(left + 0.9 * scale)       # the leftmost point is the end of the bar over the first syllable
    assert min(ys) == pytest.approx(top + 0.6 * scale)
    assert lay.circle[0] == pytest.approx(left + 3.0 * scale)
    assert lay.circle[1] == pytest.approx(top + 4.6 * scale)
    assert lay.circle[2] == pytest.approx(1.55 * scale)
    assert lay.width == pytest.approx(0.42 * scale)


def test_the_moon_circle_is_not_a_stroke():
    lay = layout((1920, 1080), 0.42)
    assert len(lay.strokes) == 9


def test_nothing_is_drawn_at_zero_and_all_of_it_at_one():
    s = ((0.0, 0.0), (10.0, 0.0), (10.0, 5.0))
    assert partial(s, 0.0) == [(0.0, 0.0)]
    assert partial(s, 1.0) == list(s)


def test_a_partial_stroke_is_cut_by_length_across_corners():
    s = ((0.0, 0.0), (10.0, 0.0), (10.0, 10.0))
    got = partial(s, 0.75)                                     # 15 of 20 units: five units down the second leg
    assert got[:2] == [(0.0, 0.0), (10.0, 0.0)]
    assert got[2] == pytest.approx((10.0, 5.0))
    assert length(got) == pytest.approx(15.0)
    assert partial(s, 0.25)[-1] == pytest.approx((5.0, 0.0))


def test_strokes_draw_one_after_another_with_a_small_overlap():
    n = 9
    p = [stroke_progress(i, n, 0.5, overlap=0.2) for i in range(n)]
    assert p == sorted(p, reverse=True)                        # earlier strokes are never behind later ones
    assert stroke_progress(0, n, 0.0, 0.2) == 0.0
    assert all(stroke_progress(i, n, 1.0, 0.2) == 1.0 for i in range(n))
    # stroke 1 starts before stroke 0 has finished
    first_done = min(q / 100 for q in range(101) if stroke_progress(0, n, q / 100, 0.2) >= 1.0)
    second_start = max(q / 100 for q in range(101) if stroke_progress(1, n, q / 100, 0.2) <= 0.0)
    assert second_start < first_done


def test_nothing_is_painted_before_the_draw_starts_and_every_stroke_after_it_ends():
    bg = (11, 16, 32)
    size = (444, 200)
    blank = Image.new("RGB", size, bg)
    lay = layout(size, 0.5)
    none = draw_mark(blank.copy(), lay, 0.0, (242, 235, 221))
    assert np.array_equal(np.asarray(none), np.asarray(blank))
    full = np.asarray(draw_mark(blank.copy(), lay, 1.0, (242, 235, 221)))
    x, y = lay.strokes[1][0]                                   # the start of the bar is on its line
    assert full[int(y), int(x) + 20].tolist() == [242, 235, 221]
    cx, cy, r = lay.circle
    assert full[int(cy), int(cx)].tolist() == list(bg)         # the circle's place is left for the moon


def test_lines_are_smooth_at_the_edge():
    size = (444, 200)
    lay = layout(size, 0.5)
    full = np.asarray(draw_mark(Image.new("RGB", size, (0, 0, 0)), lay, 1.0, (255, 255, 255)))[..., 0]
    assert ((full > 20) & (full < 235)).sum() > 100
