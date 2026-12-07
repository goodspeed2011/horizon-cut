import pytest

from measure_film import cut_table, frames_to_measure, line_summary


def test_long_shots_are_measured_at_first_middle_and_last_frame():
    assert frames_to_measure(10, 21) == [10, 15, 20]


def test_short_shots_are_not_measured_twice_on_the_same_frame():
    assert frames_to_measure(4, 5) == [4]
    assert frames_to_measure(4, 6) == [4, 5]


def shot(start, end, ys):
    frames = frames_to_measure(start, end)
    return {"start_frame": start, "end_frame": end,
            "arcs": [{"frame": f, "y_top": y} for f, y in zip(frames, ys)]}


def test_cut_table_gives_the_jump_of_the_line_across_each_cut():
    shots = [shot(0, 10, [0.50, 0.50, 0.51]), shot(10, 20, [0.48, 0.48, 0.48])]
    rows = cut_table(shots, luma=[100.0] * 10 + [40.0] * 10)
    assert len(rows) == 1
    assert rows[0]["frame"] == 10
    assert rows[0]["dy"] == pytest.approx(-0.03)
    assert rows[0]["luma_before"] == 100.0 and rows[0]["luma_after"] == 40.0


def test_a_shot_without_an_arc_leaves_the_jump_empty():
    shots = [shot(0, 10, [0.5, 0.5, 0.5]), {"start_frame": 10, "end_frame": 20, "arcs": []}]
    assert cut_table(shots, luma=[1.0] * 20)[0]["dy"] is None


def test_line_summary_is_the_median_height_and_how_far_shots_stray_from_it():
    shots = [shot(0, 10, [0.50] * 3), shot(10, 20, [0.48] * 3), shot(20, 30, [0.52] * 3),
             {"start_frame": 30, "end_frame": 40, "arcs": []}]
    s = line_summary(shots)
    assert s["y"] == pytest.approx(0.50)
    assert s["shots_with_arc"] == 3
    assert s["max_off"] == pytest.approx(0.02)
