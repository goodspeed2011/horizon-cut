import numpy as np
import pytest
from PIL import Image

from arc import find_arc
from lock import lock_crop
from synth import disc


def landing(crop, x, y, out_w=1920, out_h=1080):
    """Where the source point (x, y) ends up after the crop is scaled to the output frame, as shares."""
    return ((x + 0.5 - crop.x) / crop.w, (y + 0.5 - crop.y) / crop.h)


def test_an_arc_already_on_the_line_keeps_the_whole_frame():
    crop = lock_crop(959.5, 539.5, 1920, 1080)
    assert (crop.x, crop.y, crop.w, crop.h) == (0, 0, 1920, 1080)


def test_the_top_of_the_arc_lands_on_the_line_and_in_the_middle():
    crop = lock_crop(1056.0, 518.8, 1920, 1080)
    lx, ly = landing(crop, 1056.0, 518.8)
    assert lx == pytest.approx(0.5, abs=0.001)
    assert ly == pytest.approx(0.5, abs=0.001)


def test_the_crop_stays_inside_the_picture_and_keeps_the_output_shape():
    crop = lock_crop(700.0, 430.0, 1536, 1024)
    assert crop.x >= 0 and crop.y >= 0
    assert crop.x + crop.w <= 1536 and crop.y + crop.h <= 1024
    assert crop.w % 2 == 0 and crop.h % 2 == 0
    assert crop.w / crop.h == pytest.approx(16 / 9, rel=0.003)


def test_the_largest_crop_that_fits_is_used():
    crop = lock_crop(700.0, 430.0, 1536, 1024)          # limited by the left edge: 700.5 / 0.5 = 1401
    assert crop.w == 1400


def test_another_line_can_be_asked_for():
    crop = lock_crop(960.0, 400.0, 1920, 1080, line=0.48)
    assert landing(crop, 960.0, 400.0)[1] == pytest.approx(0.48, abs=0.002)


def test_asking_for_more_zoom_gives_a_tighter_crop():
    wide = lock_crop(960.0, 500.0, 1920, 1080)
    tight = lock_crop(960.0, 500.0, 1920, 1080, zoom=2.0)
    assert tight.w == 960 and tight.w < wide.w
    assert landing(tight, 960.0, 500.0)[1] == pytest.approx(0.5, abs=0.002)


def test_less_zoom_than_the_picture_allows_is_refused():
    with pytest.raises(ValueError):
        lock_crop(700.0, 430.0, 1536, 1024, zoom=1.0)


def test_a_locked_frame_measures_on_the_line():
    src = disc(w=1536, h=1024, x0=700, y0=430, r=1300)
    arc = find_arc(src)
    crop = lock_crop(arc.x0, arc.y0, 1536, 1024)
    out = Image.fromarray(src).crop((crop.x, crop.y, crop.x + crop.w, crop.y + crop.h)).resize((1920, 1080), Image.LANCZOS)
    locked = find_arc(np.asarray(out))
    assert locked.height_share(1080) == pytest.approx(0.5, abs=0.002)
    assert (locked.x0 + 0.5) / 1920 == pytest.approx(0.5, abs=0.01)


def test_recipe_row_has_the_arc_the_crop_and_the_zoom():
    from lock_recipe import recipe_row
    row = recipe_row(disc(w=1536, h=1024, x0=700, y0=430, r=1300), name="s01.png")
    assert row["file"] == "s01.png"
    assert row["crop"] == {"x": 0, "y": 37, "w": 1400, "h": 788}
    assert row["zoom"] == pytest.approx(1920 / 1400)
    assert row["arc"]["y"] == pytest.approx((430 + 0.5) / 1024, abs=0.001)


def test_recipe_row_for_a_picture_without_an_arc_has_no_crop():
    from lock_recipe import recipe_row
    row = recipe_row(np.full((1024, 1536, 3), 90, np.uint8), name="flat.png")
    assert row["arc"] is None and row["crop"] is None


def test_the_recipe_locks_the_top_of_the_real_outline_not_of_the_fitted_circle():
    from lock_recipe import recipe_row
    from synth import circle_edge, outline
    edge = np.maximum(circle_edge(w=1920, x0=960, y0=500, r=1500), 530.0)     # flat-topped: real top at 530
    row = recipe_row(outline(edge, w=1920, h=1080), name="flat-top.png")
    crop = row["crop"]
    assert (530 + 0.5 - crop["y"]) / crop["h"] == pytest.approx(0.5, abs=0.002)


def test_a_picture_that_fits_the_rules_has_nothing_to_report():
    from lock_recipe import recipe_row
    row = recipe_row(disc(w=1920, h=1080, x0=960, y0=540, r=1400), name="fits.png")
    assert row["problems"] == []
    assert row["radius"] == pytest.approx(1400 / row["crop"]["w"], rel=0.03)


def test_a_moon_that_fills_two_thirds_of_the_frame_fits_the_rules():
    from lock_recipe import recipe_row
    row = recipe_row(disc(w=1920, h=1080, x0=960, y0=540, r=700), name="moon.png")
    assert row["problems"] == []


def test_an_arc_that_is_only_a_small_ball_in_the_frame_is_reported_as_too_tight():
    from lock_recipe import recipe_row
    row = recipe_row(disc(w=1920, h=1080, x0=960, y0=540, r=400), name="small-circle.png")
    assert row["radius"] < 0.3
    assert any("tight" in p for p in row["problems"])


def test_an_arc_as_flat_as_a_horizon_is_reported_as_too_flat():
    from lock_recipe import recipe_row
    row = recipe_row(disc(w=1920, h=1080, x0=960, y0=540, r=3600), name="horizon.png")
    assert any("flat" in p for p in row["problems"])


def test_a_lock_point_given_by_hand_replaces_the_traced_top():
    from lock_recipe import recipe_row
    row = recipe_row(disc(w=1920, h=1080, x0=960, y0=540, r=820), name="rim.png", top=(0.45, 0.52))
    c = row["crop"]
    assert c["x"] + 0.5 * c["w"] == pytest.approx(0.45 * 1920, abs=1.5)
    assert c["y"] + 0.5 * c["h"] == pytest.approx(0.52 * 1080, abs=1.5)
    assert row["arc"]["x"] == pytest.approx(0.45, abs=0.001) and row["arc"]["y"] == pytest.approx(0.52, abs=0.001)
    assert row["arc"]["by_hand"] is True


def test_a_lock_point_given_by_hand_works_where_no_arc_is_found():
    from lock_recipe import recipe_row
    flat = np.full((1080, 1920, 3), 128, np.uint8)
    row = recipe_row(flat, name="flat.png", top=(0.5, 0.5))
    assert row["crop"] is not None and row["radius"] is None and row["problems"] == []


def test_a_picture_that_must_be_enlarged_a_lot_is_reported():
    from lock_recipe import recipe_row
    row = recipe_row(disc(w=960, h=540, x0=480, y0=270, r=1300), name="small-picture.png")
    assert row["zoom"] == pytest.approx(2.0, rel=0.02)
    assert any("enlarged" in p for p in row["problems"])


def test_a_picture_without_an_arc_reports_that():
    from lock_recipe import recipe_row
    row = recipe_row(np.full((540, 960, 3), 128, np.uint8), name="flat.png")
    assert row["problems"] == ["no arc found"]


def test_a_flat_backdrop_can_be_extended_upward_so_the_crop_need_not_be_enlarged():
    from lock_recipe import recipe_row
    img = disc(w=1920, h=1080, x0=960, y0=300, r=700)              # the top of the arc is high in the picture
    plain = recipe_row(img, name="high.png")
    extended = recipe_row(img, name="high.png", extend_top=True)
    assert plain["pad_top"] == 0 and extended["pad_top"] > 0
    assert extended["zoom"] < plain["zoom"]
    c = extended["crop"]                                          # the crop is given in the extended picture
    top_y = extended["arc"]["y"] * 1080 + extended["pad_top"]
    assert (top_y - c["y"]) / c["h"] == pytest.approx(0.5, abs=0.002)
    assert c["y"] >= 0 and c["y"] + c["h"] <= 1080 + extended["pad_top"]
    assert 0 < extended["pad_band"] < extended["arc"]["y"] * 1080   # the grain comes from above the subject only


def test_the_extension_is_never_more_than_a_fifth_of_the_picture():
    from lock_recipe import recipe_row
    row = recipe_row(disc(w=1920, h=1080, x0=960, y0=160, r=700), name="very-high.png", extend_top=True,
                     y_range=(0.05, 0.85))
    assert row["pad_top"] == round(0.2 * 1080)


def test_a_picture_that_needs_no_extension_gets_none():
    from lock_recipe import recipe_row
    row = recipe_row(disc(w=1920, h=1080, x0=960, y0=540, r=700), name="middle.png", extend_top=True)
    assert row["pad_top"] == 0


def test_a_hand_lock_point_far_from_the_traced_arc_does_not_report_that_arcs_radius():
    from lock_recipe import recipe_row
    img = disc(w=1920, h=1080, x0=960, y0=540, r=3000)             # the trace finds a flat horizon at half height
    traced = recipe_row(img, name="two-outlines.png")
    assert traced["problems"] and "too flat" in traced["problems"][0]
    by_hand = recipe_row(img, name="two-outlines.png", top=(0.5, 0.35))   # the real subject is another outline
    assert by_hand["radius"] is None and by_hand["arc"]["r"] is None
    assert not any("flat" in p or "tight" in p for p in by_hand["problems"])


def test_a_hand_lock_point_on_the_traced_arc_keeps_its_radius():
    from lock_recipe import recipe_row
    img = disc(w=1920, h=1080, x0=960, y0=540, r=900)
    row = recipe_row(img, name="rim.png", top=(0.49, 0.495))
    assert row["radius"] == pytest.approx(900 / row["crop"]["w"], rel=0.05)


def test_a_horizon_film_accepts_wide_arcs_and_reports_a_dome_in_the_middle_of_the_frame():
    from lock_recipe import HORIZON, recipe_row
    wide = recipe_row(disc(w=1920, h=1080, x0=960, y0=540, r=3800), name="horizon.png", radius=HORIZON)
    assert wide["problems"] == [] and wide["radius"] > 1.5
    dome = recipe_row(disc(w=1920, h=1080, x0=960, y0=540, r=700), name="dome.png", radius=HORIZON)
    assert any("tight" in p and "dome" in p for p in dome["problems"])
    assert HORIZON[0] < 0.9 and HORIZON[1] > 3.5          # the measured range 0.89 to 3.56, with a little room


def test_without_being_asked_the_recipe_keeps_the_moon_range():
    from lock_recipe import RADIUS, recipe_row
    row = recipe_row(disc(w=1920, h=1080, x0=960, y0=540, r=3800), name="horizon.png")
    assert any("too flat" in p for p in row["problems"]) and RADIUS == (0.3, 1.5)
