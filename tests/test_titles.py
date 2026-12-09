import numpy as np
import pytest

import titles as tt

W, H = 960, 540


def cut(**lettering):
    base = {"gap": 0.02, "light": "#FFFFFF", "dark": "#101010", "soften": 0, "halo": 0,
            "words": [{"text": "AH", "from": 20, "to": 39, "height": [0.06, 0.12]},
                      {"text": "HA", "from": 40, "to": 59, "height": [0.12, 0.24]}],
            "titles": [{"text": "HAH", "from": 60, "to": 99, "height": 0.08, "centre_y": 0.4, "fade": [10, 10]}]}
    base.update(lettering)
    return {"fps": 25, "size": [W, H], "line": 0.5,
            "shots": [{"id": "a", "frames": 20}, {"id": "b", "frames": 20}, {"id": "c", "frames": 20},
                      {"id": "end", "frames": 40}],
            "lettering": base}


def ink_box(img):
    a = np.asarray(img)[..., 3]
    ys, xs = np.nonzero(a > 128)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def test_nothing_is_drawn_before_the_first_word():
    assert tt.active(cut(), 19) == []
    assert np.asarray(tt.layer(cut(), 19))[..., 3].max() == 0


def test_each_word_shows_for_its_own_frames_only():
    assert [i["text"] for i in tt.active(cut(), 20)] == ["AH"]
    assert [i["text"] for i in tt.active(cut(), 39)] == ["AH"]
    assert [i["text"] for i in tt.active(cut(), 40)] == ["HA"]


def test_a_word_grows_evenly_by_ratio_from_its_first_frame_to_its_last():
    heights = [tt.active(cut(), f)[0]["height"] for f in range(20, 40)]
    assert heights[0] == pytest.approx(0.06) and heights[-1] == pytest.approx(0.12)
    ratios = [b / a for a, b in zip(heights, heights[1:])]
    assert max(ratios) == pytest.approx(min(ratios)) and min(ratios) > 1


def test_a_word_stands_in_the_middle_just_above_the_line():
    x0, y0, x1, y1 = ink_box(tt.layer(cut(), 20))
    assert (x0 + x1) / 2 == pytest.approx(W / 2, abs=2)
    assert y1 == pytest.approx((0.5 - 0.02) * H, abs=2)
    assert y1 - y0 == pytest.approx(0.06 * H, abs=2)


def test_the_word_keeps_its_foot_on_the_line_while_it_grows():
    _, y0, _, y1 = ink_box(tt.layer(cut(), 39))
    assert y1 == pytest.approx((0.5 - 0.02) * H, abs=2) and y1 - y0 == pytest.approx(0.12 * H, abs=2)


def test_lettering_is_light_unless_the_shot_is_marked_as_a_light_picture():
    light = np.asarray(tt.layer(cut(), 45)); dark = np.asarray(tt.layer(cut(dark_shots=[2]), 45))
    assert light[light[..., 3] > 200][:, :3].min() > 240
    assert dark[dark[..., 3] > 200][:, :3].max() < 30
    assert np.asarray(tt.layer(cut(dark_shots=[2]), 39))[..., :3].max() > 240       # shot 1 stays light


def test_a_title_fades_in_and_out_around_the_middle_of_its_place():
    assert tt.active(cut(), 60)[0]["alpha"] == pytest.approx(0.1)
    assert tt.active(cut(), 70)[0]["alpha"] == 1 and tt.active(cut(), 89)[0]["alpha"] == 1
    assert tt.active(cut(), 99)[0]["alpha"] == pytest.approx(0.1)
    x0, y0, x1, y1 = ink_box(tt.layer(cut(), 75))
    assert (y0 + y1) / 2 == pytest.approx(0.4 * H, abs=2) and (x0 + x1) / 2 == pytest.approx(W / 2, abs=2)


def test_a_title_can_rise_between_two_frames():
    c = cut(titles=[{"text": "HAH", "from": 60, "to": 99, "height": 0.08, "centre_y": [0.4, 0.3], "move": [70, 90]}])
    ys = [tt.active(c, f)[0]["centre_y"] for f in (60, 70, 80, 90, 99)]
    assert ys[0] == ys[1] == pytest.approx(0.4) and ys[3] == ys[4] == pytest.approx(0.3)
    assert 0.3 < ys[2] < 0.4


def test_a_soft_dark_halo_can_sit_under_light_lettering():
    a = np.asarray(tt.layer(cut(halo=0.3), 30))
    x0, y0, x1, y1 = ink_box(tt.layer(cut(), 30))
    near = a[y0 - 6, (x0 + x1) // 2]
    assert 0 < near[3] <= 0.3 * 255 + 1 and near[:3].max() < 40


def test_the_layer_movie_is_never_written_over_an_existing_file(tmp_path):
    out = tmp_path / "t.mov"; out.write_bytes(b"x")
    with pytest.raises(SystemExit):
        tt.main(["x.json", "--out", str(out)])


def test_a_font_that_cannot_be_read_stops_the_tool_before_anything_is_written(tmp_path):
    import json
    edit = tmp_path / "cut.json"; edit.write_text(json.dumps(cut()))
    out = tmp_path / "t.mov"
    with pytest.raises(SystemExit, match="cannot read the font"):
        tt.main([str(edit), "--font", str(tmp_path / "missing.otf"), "--out", str(out)])
    assert not out.exists()
