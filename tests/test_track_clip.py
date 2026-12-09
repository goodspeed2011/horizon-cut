"""tools/track_clip.py: the top of the arc through every frame of a clip."""
import pytest

import track_clip as tc
from synth import disc


def test_an_arc_that_sinks_is_followed_frame_by_frame():
    frames = [disc(x0=480, y0=250 + 2 * k, r=900) for k in range(6)]
    ys, xs, rs = tc.track_frames(frames, scale=540)
    for k, y in enumerate(ys):
        assert y == pytest.approx(250 + 2 * k, abs=1.0)
    assert all(x == pytest.approx(0.5, abs=0.02) for x in xs)
    assert rs[0] == pytest.approx(900 / 960, rel=0.05)
    s = tc.summary(ys)
    assert s["drift"] == pytest.approx(10, abs=1.5) and s["range"] == pytest.approx(10, abs=1.5)


def test_heights_are_given_in_pixels_of_the_scale():
    ys, _, _ = tc.track_frames([disc(x0=480, y0=270, r=900)], scale=1080)
    assert ys[0] == pytest.approx(540, abs=2.0)


def test_no_arc_gives_no_summary():
    assert tc.summary([None, None]) is None
