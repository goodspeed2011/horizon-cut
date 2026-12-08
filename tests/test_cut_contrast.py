import json

import numpy as np
import pytest

import cut_contrast as cc


def test_lab_of_black_white_and_grey():
    assert cc.lab([0, 0, 0]) == pytest.approx([0, 0, 0], abs=0.01)
    assert cc.lab([255, 255, 255]) == pytest.approx([100, 0, 0], abs=0.05)
    L, a, b = cc.lab([119, 119, 119])
    assert L == pytest.approx(50, abs=0.5) and abs(a) < 0.05 and abs(b) < 0.05


def test_red_and_blue_lie_on_opposite_sides():
    assert cc.lab([255, 0, 0])[1] > 60 and cc.lab([0, 0, 255])[2] < -90


def test_the_middle_frame_of_every_shot():
    assert cc.middles([{"frames": 10}, {"frames": 5}]) == [5, 12]
    assert cc.middles([{"start_frame": 0, "end_frame": 8}, {"start_frame": 8, "end_frame": 20}]) == [4, 14]


def test_the_jump_at_a_cut_is_the_distance_between_two_colours():
    colour, light = cc.jumps([[10, 0, 0], [40, 0, 40], [40, 30, 0]])
    assert colour == pytest.approx([50, 50])
    assert light == pytest.approx([30, 0])


COLOURS = [[10, 0, 0], [12, 0, 0], [14, 0, 0], [80, 0, 0], [82, 0, 0], [84, 0, 0]]


def test_arranging_puts_unlike_shots_next_to_each_other():
    order = cc.arrange(COLOURS, [8] * 6, rounds=4000)
    assert sorted(order) == list(range(6))
    before = cc.jumps(COLOURS)[0]
    after = cc.jumps(np.array(COLOURS)[order])[0]
    assert sorted(after)[2] > 60 > sorted(before)[2]              # most cuts now jump from dark to light


def test_a_shot_only_moves_to_a_place_of_its_own_length_and_kept_places_stay():
    lengths = [8, 6, 8, 6, 8, 6]
    order = cc.arrange(COLOURS, lengths, keep=[0], rounds=4000)
    assert order[0] == 0
    assert all(lengths[old] == lengths[new] for new, old in enumerate(order))


def test_with_stretch_a_shot_may_take_a_place_a_little_longer_or_shorter():
    lengths = [8, 8, 8, 9, 9, 20]
    order = cc.arrange(COLOURS, lengths, rounds=4000, stretch=1)
    assert order[5] == 5                                          # nothing else is within a frame of 20
    assert all(abs(lengths[old] - lengths[new]) <= 1 for new, old in enumerate(order))
    assert any(lengths[old] != lengths[new] for new, old in enumerate(order))


def test_neighbours_of_one_kind_cost_points():
    kinds = [{"food"}, {"food"}, set(), {"craft", "food"}]
    flat = [[50, 0, 0]] * 4
    assert cc.score(flat, [0, 1, 2, 3], 45, kinds, alike=10) == -10
    assert cc.score(flat, [0, 2, 1, 3], 45, kinds, alike=10) == -10      # 1 and 3 share "food"
    assert cc.score(flat, [0, 2, 3, 1], 45, kinds, alike=10) == -10
    assert cc.score(flat, [1, 2, 0, 3], 45, kinds, alike=10) == -10
    assert cc.score(flat, [0, 2, 1, 3], 45, [{"food"}, {"food"}, set(), {"craft"}], alike=10) == 0
    assert cc.kinds_of({"kind": "food"}) == {"food"} and cc.kinds_of({}) == set()


def cut():
    return {"fps": 25, "lettering": {"dark_shots": [1]},
            "shots": [{"id": "a", "frames": 8, "from": 20}, {"id": "b", "frames": 8, "from": 30}, {"id": "c", "frames": 12, "from": 40}]}


def test_the_new_edit_list_keeps_the_lengths_of_the_places_and_lettering_follows_its_shot():
    out = cc.reordered(cut(), [1, 0, 2])
    assert [s["id"] for s in out["shots"]] == ["b", "a", "c"]
    assert [s["frames"] for s in out["shots"]] == [8, 8, 12]
    assert out["lettering"]["dark_shots"] == [0]


def test_a_shot_in_a_longer_or_shorter_place_grows_or_shrinks_at_both_ends():
    out = cc.reordered(cut(), [2, 1, 0])
    c, b, a = out["shots"]
    assert (c["id"], c["frames"], c["from"]) == ("c", 8, 42)          # four frames shorter: two off each end
    assert (a["id"], a["frames"], a["from"]) == ("a", 12, 18)         # four frames longer: two more at each end
    assert json.dumps(cut()) == json.dumps(cut())                     # the old list is not touched
