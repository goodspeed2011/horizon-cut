"""tools/measure_clip.py: movement and fine detail of a clip."""
import numpy as np
import pytest

import measure_clip as mc
from synth import blocks


def test_a_blurred_picture_has_less_fine_detail_than_a_sharp_one():
    sharp = blocks(w=320, h=180, size=2)
    soft = ((sharp[:-1, :-1].astype(np.float32) + sharp[1:, 1:] + sharp[:-1, 1:] + sharp[1:, :-1]) / 4).astype(np.uint8)
    assert mc.lap_var(soft) < 0.5 * mc.lap_var(sharp)


def test_the_box_is_where_detail_is_read():
    img = np.zeros((100, 200, 3), np.uint8)
    img[10:50, 20:80] = blocks(w=60, h=40, size=2)
    assert mc.lap_var(mc.crop(img, (100, 60, 190, 95))) == 0
    assert mc.lap_var(mc.crop(img, (20, 10, 80, 50))) > 0
    assert mc.crop(img, None) is img


def test_a_still_clip_does_not_move_and_a_sliding_one_does():
    base = blocks(w=200, h=120, size=4).astype(np.float32)
    still = mc.motion([base.copy() for _ in range(9)])
    assert still["step_mean"] == 0 and still["moved_share_last"] == 0
    slide = mc.motion([np.roll(base, 2 * k, axis=1) for k in range(9)])
    assert slide["step_mean"] > 10 and slide["moved_share_last"] > 0.5


def test_detail_of_the_first_middle_and_last_frame_against_the_start():
    start = blocks(w=64, h=36, size=2)
    flat = np.full_like(start, 128)
    got = mc.detail(iter([start, flat, flat, start]), 4, mc.lap_var(start), None, (64, 36))
    assert got["first"] == pytest.approx(1.0) and got["middle"] == 0 and got["last"] == pytest.approx(1.0)
