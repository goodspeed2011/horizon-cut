import json
import subprocess

import numpy as np
import pytest
from PIL import Image

import render_cut as rc
from synth import blocks, full_moon

CROP = {"x": 100, "y": 50, "w": 800, "h": 450}


def cut(**extra):
    base = {"fps": 25, "size": [1920, 1080], "line": 0.5, "centre": 0.5, "background": "#0B1020",
            "shots": [{"file": "a.png", "frames": 10}, {"file": "b.png", "frames": 5, "push": 0.1}]}
    base.update(extra)
    return base


END = {"disc": "m.png", "frames": 100, "hold": 12, "move": [12, 50], "draw": [40, 72],
       "start_radius": 0.34, "unit": 0.42, "colour": "#F2EBDD"}


def test_the_film_is_the_shots_plus_the_end():
    assert rc.frame_count(cut()) == 15
    assert rc.frame_count(cut(end=END)) == 115


def test_a_film_frame_belongs_to_one_shot_and_a_local_frame():
    c = cut(end=END)
    assert rc.locate(c, 0) == ("shot", 0, 0)
    assert rc.locate(c, 9) == ("shot", 0, 9)
    assert rc.locate(c, 10) == ("shot", 1, 0)
    assert rc.locate(c, 14) == ("shot", 1, 4)
    assert rc.locate(c, 15) == ("end", None, 0)
    assert rc.locate(c, 114) == ("end", None, 99)
    with pytest.raises(IndexError):
        rc.locate(c, 115)


def test_cubic_ease_is_flat_at_the_ends_and_half_in_the_middle():
    assert rc.ease(0.0) == 0.0 and rc.ease(1.0) == 1.0
    assert rc.ease(0.5) == pytest.approx(0.5)
    assert rc.ease(0.1) < 0.1 < rc.ease(0.9)
    assert rc.ease(-1) == 0.0 and rc.ease(2) == 1.0


def test_colours_come_from_hex():
    assert rc.parse_colour("#0B1020") == (11, 16, 32)


def test_the_arc_top_is_where_the_crop_puts_it():
    assert rc.arc_top(CROP, 0.5, 0.5) == (500.0, 275.0)
    assert rc.arc_top(CROP, 0.48, 0.5)[1] == pytest.approx(50 + 0.48 * 450)


def test_without_a_push_the_window_is_the_crop():
    assert rc.source_window(CROP, 0.5, 0.5, 0.0, 3, 10) == (100, 50, 800, 450)
    assert rc.source_window(CROP, 0.5, 0.5, 0.1, 0, 10) == (100, 50, 800, 450)


def test_a_push_shrinks_the_window_about_the_arc_top():
    top = rc.arc_top(CROP, 0.5, 0.5)
    x, y, w, h = rc.source_window(CROP, 0.5, 0.5, 0.1, 9, 10)          # the last frame: scale 1.1
    assert w == pytest.approx(800 / 1.1) and h == pytest.approx(450 / 1.1)
    # the arc top is at the same share of the window, so it lands on the same output pixel
    assert (top[0] - x) / w == pytest.approx(0.5)
    assert (top[1] - y) / h == pytest.approx(0.5)


def test_the_arc_top_lands_on_one_pixel_in_every_frame_even_off_centre():
    crop = {"x": 10, "y": 20, "w": 640, "h": 360}
    top = rc.arc_top(crop, 0.45, 0.4)
    for local in (0, 3, 24):
        x, y, w, h = rc.source_window(crop, 0.45, 0.4, 0.03, local, 25)
        assert (top[0] - x) / w * 1920 == pytest.approx(0.4 * 1920)
        assert (top[1] - y) / h * 1080 == pytest.approx(0.45 * 1080)


def test_a_one_frame_shot_does_not_divide_by_zero():
    assert rc.source_window(CROP, 0.5, 0.5, 0.1, 0, 1) == (100, 50, 800, 450)


CAPTION = {"words": ["a", "b", "c"], "starts": [0, 25, 50], "until": 75, "y": 0.2, "height": 0.055,
           "colour": "#F2EBDD"}


def test_words_appear_at_their_start_frame_and_stay():
    assert rc.caption_state(CAPTION, 0)[0][2] == pytest.approx(0.25)
    assert [i for i, _, _ in rc.caption_state(CAPTION, 30)] == [0, 1]
    assert [i for i, _, _ in rc.caption_state(CAPTION, 74)] == [0, 1, 2]


def test_words_fade_in_over_four_frames():
    alphas = [dict((i, a) for i, _, a in rc.caption_state(CAPTION, f)).get(1) for f in (24, 25, 26, 27, 28, 29)]
    assert alphas == [None, 0.25, 0.5, 0.75, 1.0, 1.0]


def test_all_words_go_at_until():
    assert rc.caption_state(CAPTION, 75) == []
    assert rc.caption_state(CAPTION, 500) == []


def test_words_are_set_in_one_centred_line():
    xs = rc.caption_positions([100.0, 50.0, 150.0], 10.0, 1000)
    assert xs == [pytest.approx(x) for x in (340.0, 450.0, 510.0)]       # 300 of words + 2 gaps of 10 = 320, so the line starts at 340


def test_a_disc_is_found_by_its_bright_pixels():
    img = full_moon(960, 540, cx=412.5, cy=290.0, r=180.0)
    cx, cy, r = rc.detect_disc(img)
    assert cx == pytest.approx(412.5, abs=1.0)
    assert cy == pytest.approx(290.0, abs=1.0)
    assert r == pytest.approx(180.0, abs=1.0)


def test_the_end_starts_as_a_locked_shot():
    cx, cy, r = rc.end_disc(cut(end=END), 0)
    assert r == pytest.approx(0.34 * 1920)
    assert cx == pytest.approx(960)
    assert cy - r == pytest.approx(540)                  # the top of the disc is on the line
    assert rc.end_disc(cut(end=END), 12) == (cx, cy, r)  # and it stays there until the move begins


def test_the_end_finishes_on_the_circle_of_the_wordmark():
    from wordmark import layout
    want = layout((1920, 1080), 0.42).circle
    got = rc.end_disc(cut(end=END), 50)
    assert got == pytest.approx(want)
    assert rc.end_disc(cut(end=END), 99) == pytest.approx(want)


def test_the_move_eases_between_the_two_places():
    start, finish = rc.end_disc(cut(end=END), 0), rc.end_disc(cut(end=END), 50)
    mid = rc.end_disc(cut(end=END), 31)                  # halfway through [12, 50]
    assert mid[2] == pytest.approx((start[2] + finish[2]) / 2)
    early = rc.end_disc(cut(end=END), 15)
    assert abs(early[2] - start[2]) < 0.1 * abs(finish[2] - start[2])


def test_the_draw_progress_runs_over_its_window():
    assert rc.draw_progress(END, 39) == 0.0
    assert rc.draw_progress(END, 56) == pytest.approx(0.5)
    assert rc.draw_progress(END, 72) == 1.0 and rc.draw_progress(END, 99) == 1.0


def test_the_encoder_command_has_no_overwrite_flag_and_the_house_settings():
    cmd = rc.ffmpeg_cmd((1920, 1080), 25, "out.mp4")
    assert "-y" not in cmd
    assert cmd[cmd.index("-crf") + 1] == "14" and cmd[cmd.index("-preset") + 1] == "slow"
    assert cmd[cmd.index("-c:v") + 1] == "libx264" and "yuv420p" in cmd and "+faststart" in cmd
    assert cmd[cmd.index("-r") + 1] == "25" and cmd[-1] == "out.mp4"


def test_a_missing_picture_is_named_in_the_error(tmp_path):
    lock = {"pictures": [{"file": "a.png", "crop": CROP}]}
    (tmp_path / "a.png").write_bytes(b"x")
    with pytest.raises(rc.CutError, match="b.png"):
        rc.check_inputs(cut(), lock, tmp_path)


def test_a_cut_with_a_caption_needs_a_font():
    with pytest.raises(rc.CutError, match="font"):
        rc.check_font(cut(caption=CAPTION), None)
    rc.check_font(cut(), None)


# ---- end to end, tiny ----

def setup_inputs(tmp_path, with_end=False):
    stills = tmp_path / "stills"
    stills.mkdir()
    Image.fromarray(blocks(160, 90)).save(stills / "a.png")
    Image.fromarray(blocks(160, 90, seed=5)).save(stills / "b.png")
    Image.fromarray(full_moon(160, 90, 80, 45, 30)).save(stills / "m.png")
    crop = {"x": 0, "y": 0, "w": 160, "h": 90}
    lock = tmp_path / "lock.json"
    lock.write_text(json.dumps({"pictures": [{"file": "a.png", "crop": crop}, {"file": "b.png", "crop": crop}]}))
    spec = {"fps": 25, "size": [64, 36], "line": 0.5, "centre": 0.5, "background": "#0B1020",
            "shots": [{"file": "a.png", "frames": 3}, {"file": "b.png", "frames": 2, "push": 0.1}]}
    if with_end:
        spec["end"] = dict(END, frames=6, hold=1, move=[1, 3], draw=[2, 5], unit=0.42)
    cut_path = tmp_path / "cut.json"
    cut_path.write_text(json.dumps(spec))
    return cut_path, lock, stills


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,nb_read_frames", "-of", "json", str(path)],
                         stdout=subprocess.PIPE, check=True).stdout
    return json.loads(out)["streams"][0]


def test_a_tiny_cut_renders_to_a_video_of_the_right_size_and_length(tmp_path):
    cut_path, lock, stills = setup_inputs(tmp_path, with_end=True)
    out = tmp_path / "out" / "cut.mp4"
    rc.main([str(cut_path), "--lock", str(lock), "--stills", str(stills), "--out", str(out)])
    info = probe(out)
    assert (int(info["width"]), int(info["height"]), int(info["nb_read_frames"])) == (64, 36, 11)


def test_an_existing_output_is_never_overwritten(tmp_path):
    cut_path, lock, stills = setup_inputs(tmp_path)
    out = tmp_path / "taken.mp4"
    out.write_bytes(b"keep")
    with pytest.raises(SystemExit):
        rc.main([str(cut_path), "--lock", str(lock), "--stills", str(stills), "--out", str(out)])
    assert out.read_bytes() == b"keep"


def test_single_frames_are_written_as_png_and_not_overwritten(tmp_path):
    cut_path, lock, stills = setup_inputs(tmp_path, with_end=True)
    folder = tmp_path / "f"
    args = [str(cut_path), "--lock", str(lock), "--stills", str(stills), "--frame", "0", "--frame", "8",
            "--frames-out", str(folder)]
    rc.main(args)
    assert sorted(p.name for p in folder.iterdir()) == ["frame-00000.png", "frame-00008.png"]
    assert Image.open(folder / "frame-00008.png").size == (64, 36)
    with pytest.raises(SystemExit):
        rc.main(args)


def test_a_part_of_the_film_can_be_rendered_on_its_own(tmp_path):
    cut_path, lock, stills = setup_inputs(tmp_path, with_end=True)
    out = tmp_path / "end.mp4"
    rc.main([str(cut_path), "--lock", str(lock), "--stills", str(stills), "--out", str(out), "--range", "5-10"])
    assert int(probe(out)["nb_read_frames"]) == 6


def test_a_part_outside_the_film_is_refused(tmp_path):
    cut_path, lock, stills = setup_inputs(tmp_path, with_end=True)
    with pytest.raises(SystemExit):
        rc.main([str(cut_path), "--lock", str(lock), "--stills", str(stills), "--out", str(tmp_path / "x.mp4"),
                 "--range", "9-11"])
    assert not (tmp_path / "x.mp4").exists()


def test_the_range_of_a_part_is_first_and_last_frame_inclusive():
    assert rc.parse_range("5-10", 11) == (5, 10)
    assert rc.parse_range(None, 11) == (0, 10)
    with pytest.raises(rc.CutError):
        rc.parse_range("7-3", 11)


def test_a_shot_whose_recipe_extends_the_picture_renders_from_the_extended_picture(tmp_path):
    import backdrop
    cut_path, lock, stills = setup_inputs(tmp_path)
    cut, plain_recipe = json.loads(cut_path.read_text()), json.loads(lock.read_text())
    recipe = json.loads(lock.read_text())
    recipe["pictures"][0].update(pad_top=30, pad_band=20, crop={"x": 0, "y": 0, "w": 160, "h": 90})
    frame = np.asarray(rc.Renderer(cut, recipe, stills).frame(0)).astype(int)
    taller = backdrop.extend_top(Image.open(stills / "a.png").convert("RGB"), 30, 20)
    want = np.asarray(taller.resize((64, 36), Image.LANCZOS, box=(0, 0, 160, 90))).astype(int)
    assert np.abs(frame - want).max() <= 1
    plain = np.asarray(rc.Renderer(cut, plain_recipe, stills).frame(0)).astype(int)
    assert np.abs(frame - plain).max() > 30                      # and it is not the picture without the extension
