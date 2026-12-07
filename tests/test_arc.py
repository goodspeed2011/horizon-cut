import numpy as np
import pytest

from arc import find_arc
from synth import disc


def test_finds_the_top_of_a_centred_disc():
    img = disc(x0=480, y0=270, r=900)
    arc = find_arc(img)
    assert arc.y0 == pytest.approx(270, abs=1.0)
    assert arc.x0 == pytest.approx(480, abs=6.0)
    assert arc.r == pytest.approx(900, rel=0.03)


def test_finds_an_off_centre_arc_on_a_full_hd_frame():
    img = disc(w=1920, h=1080, x0=1090, y0=531, r=2300)
    arc = find_arc(img)
    assert arc.y0 == pytest.approx(531, abs=1.0)
    assert arc.x0 == pytest.approx(1090, abs=12.0)


def test_a_title_sitting_on_the_arc_does_not_move_it():
    img = disc(x0=480, y0=270, r=700)
    img[236:262, 400:560] = (240, 240, 240)          # a block of "text" just above the top
    arc = find_arc(img)
    assert arc.y0 == pytest.approx(270, abs=1.0)


def test_prefers_the_outline_over_a_stronger_band_inside_the_subject():
    from synth import paint_disc
    img = disc(x0=480, y0=250, r=700, fg=(120, 70, 50), bg=(12, 12, 14))      # outline: modest contrast
    img = paint_disc(img, x0=480, y0=300, r=650, fg=(250, 250, 250))          # inner band: very strong
    arc = find_arc(img)
    assert arc.y0 == pytest.approx(250, abs=1.5)


def test_a_frame_without_an_arc_gives_none():
    flat = np.full((540, 960, 3), 90, np.uint8)
    assert find_arc(flat) is None


def test_a_textured_subject_still_gives_its_outline():
    rng = np.random.default_rng(7)
    img = disc(x0=500, y0=280, r=800, fg=(200, 200, 200), bg=(8, 8, 8)).astype(np.int16)
    noise = rng.integers(-110, 60, size=(540, 960, 1))
    inside = img[..., :1] > 100
    img = np.clip(img + noise * inside, 0, 255).astype(np.uint8)
    arc = find_arc(img)
    assert arc.y0 == pytest.approx(280, abs=1.5)


def test_tracking_follows_an_arc_that_has_moved_a_little():
    from arc import track_arc
    before = find_arc(disc(x0=480, y0=270, r=800))
    moved = disc(x0=486, y0=277, r=800)
    arc = track_arc(moved, before)
    assert arc.y0 == pytest.approx(277, abs=1.0)


def test_support_is_the_share_of_the_width_where_the_edge_follows_the_circle():
    whole = disc(x0=480, y0=270, r=800)
    half = whole.copy()
    half[:, 480:] = (10, 10, 14)                      # the right half of the subject is gone
    assert find_arc(whole).support > 0.9
    assert find_arc(half).support == pytest.approx(0.5, abs=0.08)


def test_height_is_reported_as_a_share_of_the_frame():
    arc = find_arc(disc(w=960, h=540, x0=480, y0=269.5, r=900))
    assert arc.height_share(540) == pytest.approx(0.5, abs=0.002)


def test_a_busy_background_above_the_subject_is_not_taken_for_an_arc():
    from synth import blocks, paint_disc
    img = paint_disc(blocks(), x0=480, y0=270, r=800, fg=(40, 200, 150))
    arc = find_arc(img)
    assert arc.y0 == pytest.approx(270, abs=2.0)


def test_a_busy_subject_under_a_plain_background_gives_its_outline():
    from synth import blocks
    img = blocks(seed=5)
    plain = disc(x0=480, y0=270, r=800, fg=(0, 0, 0), bg=(255, 255, 255))[..., :1] > 127
    img = np.where(plain, np.uint8(12), img)
    arc = find_arc(img)
    assert arc.y0 == pytest.approx(270, abs=2.0)


def test_a_drawn_line_counts_as_an_arc():
    from synth import ring
    arc = find_arc(ring(x0=480, y0=270, r=800, thick=4))
    assert 268.0 <= arc.y0 <= 276.0


def test_on_a_clean_circle_the_top_is_the_top_of_the_circle():
    arc = find_arc(disc(x0=470, y0=270, r=900))
    assert arc.top_y == pytest.approx(270, abs=0.5)
    assert arc.top_x == pytest.approx(470, abs=6.0)


def test_the_top_follows_the_real_outline_where_it_is_flatter_than_a_circle():
    from synth import circle_edge, outline
    edge = np.maximum(circle_edge(x0=480, y0=262, r=700), 280.0)        # the cap of the circle is cut flat
    arc = find_arc(outline(edge))
    assert arc.top_y == pytest.approx(280, abs=1.5)


def test_the_top_averages_over_small_bumps_instead_of_taking_the_highest():
    from synth import circle_edge, outline
    x = np.arange(960)
    edge = circle_edge(x0=480, y0=270, r=900) + 6.0 * np.sin(x / 9.0)   # bumps 6 px high, 57 px apart
    arc = find_arc(outline(edge))
    assert arc.top_y == pytest.approx(270, abs=1.5)


def test_the_top_is_the_same_point_of_the_picture_after_a_crop():
    from synth import circle_edge, outline
    edge = np.maximum(circle_edge(w=1920, x0=1000, y0=500, r=1500), 530.0)
    edge[1150:1300] += 14.0                                             # a notch beside the top
    img = outline(edge, w=1920, h=1080)
    whole = find_arc(img)
    part = find_arc(img[60:960, 160:1760])                              # 1600 x 900 window
    assert part.top_y + 60 == pytest.approx(whole.top_y, abs=1.5)


def test_lettering_just_above_the_outline_does_not_lift_the_top():
    img = disc(w=1920, h=1080, x0=960, y0=540, r=2600, fg=(214, 205, 190), bg=(120, 96, 60))
    rng = np.random.default_rng(2)
    for x in range(620, 1300, 46):                    # a word: bright strokes whose tops are 30-50 px above
        top = 540 - int(rng.integers(30, 50))         # the outline and whose feet stop 12 px short of it
        img[top:528, x:x + 30] = (245, 245, 245)
    arc = find_arc(img)
    assert arc.top_y == pytest.approx(540, abs=1.5)
