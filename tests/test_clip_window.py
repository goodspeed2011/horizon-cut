import numpy as np
import pytest

import clip_window as cw


def test_with_a_steady_arc_the_liveliest_run_of_frames_is_taken():
    tops = [0.5] * 40
    motion = [1.0] * 20 + [5.0] * 10 + [1.0] * 10
    assert cw.pick(tops, motion, frames=10) == (20, pytest.approx(0.0))


def test_frames_where_the_arc_has_left_the_line_are_avoided():
    tops = [0.5] * 20 + [0.53] * 20
    motion = [1.0] * 20 + [9.0] * 20
    start, off = cw.pick(tops, motion, frames=10)
    assert start + 10 <= 21 and off == pytest.approx(0.0)          # at most one frame off, as for a misread


def test_one_misread_frame_does_not_spoil_a_run():
    tops = [0.5] * 40
    tops[25] = 0.58
    motion = [1.0] * 20 + [5.0] * 10 + [1.0] * 10
    assert cw.pick(tops, motion, frames=10)[0] == 20


def test_frames_where_no_arc_was_read_are_left_out_of_the_judgement():
    tops = [0.5, None, 0.5, None] * 10
    assert cw.pick(tops, [1.0] * 40, frames=10)[1] == pytest.approx(0.0)


def test_the_first_frames_of_a_clip_can_be_kept_free():
    tops, motion = [0.5] * 40, [9.0] * 10 + [1.0] * 30
    assert cw.pick(tops, motion, frames=10, first=12)[0] >= 12


def test_when_no_run_is_on_the_line_the_nearest_one_is_given_with_how_far_off_it_is():
    tops = [0.52] * 20 + [0.54] * 20
    start, off = cw.pick(tops, [1.0] * 40, frames=10)
    assert start + 10 <= 20 and off == pytest.approx(0.02)


def test_a_clip_shorter_than_the_shot_is_refused():
    with pytest.raises(ValueError, match="frames"):
        cw.pick([0.5] * 8, [1.0] * 8, frames=10)


def test_the_line_of_a_clip_is_where_its_first_frames_have_the_arc():
    assert cw.start_line([0.471, None, 0.472, None, 0.470, None, 0.39, None, 0.39]) == pytest.approx(0.471)
    assert cw.start_line([None, None, 0.48, None, 0.48, None, 0.48]) == pytest.approx(0.48)
    assert cw.start_line([None] * 10) is None


def test_an_arc_read_off_the_line_gets_the_crop_that_puts_its_top_back_on_it():
    c = cw.relock((913 / 1920, 459 / 1080), (1920, 1080))
    assert c["w"] / c["h"] == pytest.approx(16 / 9, abs=0.01)
    assert (459 - c["y"]) / c["h"] == pytest.approx(0.5, abs=0.002)
    assert c["x"] >= 0 and c["y"] >= 0 and c["x"] + c["w"] <= 1920 and c["y"] + c["h"] <= 1080


def test_an_arc_that_sits_on_the_line_needs_no_crop():
    assert cw.relock((0.5, 0.5), (1920, 1080)) is None
    assert cw.relock((0.5, 0.504), (1920, 1080)) is None            # 4 px: inside the tolerance


def test_only_the_height_is_corrected_and_the_crop_stays_in_the_middle():
    # the reference has its arc tops anywhere between 43 % and 55 % of the width, and a flat arc has no sharp top
    for x in (0.2, 0.477, 0.53):
        c = cw.relock((x, 0.52), (1920, 1080))
        assert c["x"] + c["w"] / 2 == pytest.approx(960, abs=1)
        assert (0.52 * 1080 - c["y"]) / c["h"] == pytest.approx(0.5, abs=0.002)
    assert cw.relock((0.2, 0.5), (1920, 1080)) is None


def test_with_no_arc_read_anywhere_the_liveliest_run_is_taken():
    motion = [1.0] * 20 + [5.0] * 10 + [1.0] * 10
    assert cw.pick([None] * 40, motion, frames=10)[0] == 20


def test_an_arc_whose_top_is_far_from_the_line_is_not_the_arc_of_the_shot():
    from synth import disc
    far = disc(x0=480.0, y0=90.0, r=700.0)                      # top at 17 % of the height
    near = disc(x0=480.0, y0=272.0, r=900.0)
    tops, _ = cw.measure(np.stack([far, near, far, near]), step=1)
    assert tops[0] is None and tops[2] is None
    assert tops[1] == pytest.approx(272.5 / 540, abs=0.01)


def test_the_top_of_a_run_is_the_middle_reading_of_its_frames():
    from synth import disc
    frames = np.stack([disc(x0=500.0, y0=250.0)] * 5 + [disc(x0=500.0, y0=200.0)] + [disc(x0=500.0, y0=250.0)] * 4)
    x, y = cw.run_top(frames, 0, 10, step=1)
    assert x == pytest.approx(500.5 / 960, abs=0.004)
    assert y == pytest.approx(250.5 / 540, abs=0.004)
