import numpy as np
import pytest

import beat as bt

RATE = bt.RATE


def clicks(moments, seconds, rate=RATE):
    """Short strokes (a burst that dies away in 30 ms) at the named moments over a quiet hum."""
    n = int(seconds * rate)
    t = np.arange(n) / rate
    out = 0.01 * np.sin(2 * np.pi * 110 * t)
    burst = np.random.default_rng(1).standard_normal(int(0.03 * rate)) * np.linspace(1, 0, int(0.03 * rate)) ** 2
    for m in moments:
        a = int(m * rate)
        out[a:a + len(burst)] += burst[:max(0, n - a)]
    return out


def test_cuts_are_the_first_frames_of_all_shots_but_the_first():
    assert bt.cuts({"shots": [{"frames": 28}, {"frames": 14}, {"frames": 7}]}) == [28, 42]


def test_cuts_are_sorted_into_beats_half_beats_and_the_rest():
    beat = {"frames": 14, "first": 0}
    assert bt.sort_cuts([28, 35, 42, 47], beat) == ([28, 42], [35], [47])
    assert bt.sort_cuts([30, 37, 40], {"frames": 14, "first": 2}) == ([30], [37], [40])


def test_the_beat_of_a_list_of_cuts_is_found():
    frames = [3 + 7 * k for k in (2, 4, 5, 6, 8, 9, 11, 12, 14, 15, 17, 20, 21, 23)]
    per, first, share, chance = bt.find(frames)
    assert per == pytest.approx(14) and first == pytest.approx(3)
    assert share == 1.0 and chance == pytest.approx(1 / 7)


def test_cuts_that_fall_anywhere_have_no_beat_to_speak_of():
    frames = np.cumsum(np.random.default_rng(4).integers(5, 16, 40))
    per, first, share, chance = bt.find(frames)
    assert share - chance < 0.35


def test_strokes_on_the_lines_are_read_as_on_them():
    gap = 0.28
    found = bt.strokes(*bt.rises(clicks([k * gap for k in range(1, 20)], 6.0)))
    assert len(found) == 19
    assert bt.sort_strokes(found, 2 * gap) == [9, 10, 0, 0]
    assert all(bt.struck(found, [k * gap for k in range(1, 20)]))


def test_strokes_between_the_lines_are_read_as_off_them():
    gap = 0.28
    found = bt.strokes(*bt.rises(clicks([(k + 0.5) * gap for k in range(1, 20)], 6.0)))
    assert bt.sort_strokes(found, 2 * gap) == [0, 0, 19, 0]
    assert bt.sort_strokes([m + 0.07 for m in found], 2 * gap)[3] == 19
    assert not any(bt.struck(found, [k * gap for k in range(2, 20)]))
    assert bt.struck([], [1.0]) == [False]


def test_a_stroke_is_placed_within_a_hundredth_of_a_second():
    found = bt.strokes(*bt.rises(clicks([1.0, 2.5], 4.0)))
    assert len(found) == 2
    assert abs(found[0] - 1.0) < 0.012 and abs(found[1] - 2.5) < 0.012


def test_a_report_needs_a_beat_in_the_edit_list(tmp_path):
    path = tmp_path / "cut.json"
    path.write_text('{"fps": 25, "shots": [{"frames": 14}, {"frames": 14}]}')
    with pytest.raises(SystemExit, match="beat"):
        bt.main([str(path)])


def test_the_report_counts_the_cuts(tmp_path, capsys):
    path = tmp_path / "cut.json"
    path.write_text('{"fps": 25, "beat": {"frames": 14, "first": 0}, '
                    '"shots": [{"frames": 28}, {"frames": 7}, {"frames": 5}, {"frames": 16}]}')
    bt.main([str(path)])
    out = capsys.readouterr().out
    assert "107 a minute" in out and "4 beats long" in out
    assert "On a beat 1, on a half beat 1, elsewhere 1: frame 40 (beat 2.86)" in out
