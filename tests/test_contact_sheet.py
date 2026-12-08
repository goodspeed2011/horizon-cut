"""One picture that shows every shot of a finished film."""
import json

import numpy as np
import pytest
from PIL import Image

import contact_sheet as cs
import render_cut as rc
from frames import iter_frames
from test_render_cut import setup_inputs


def test_one_frame_is_picked_from_the_middle_of_each_shot_and_the_last_frame_of_the_closing():
    cut = {"shots": [{"file": "a.png", "frames": 3}, {"file": "b.png", "frames": 2}]}
    assert cs.picks(cut) == [1, 4]
    assert cs.picks(dict(cut, end={"frames": 6})) == [1, 4, 10]


def film(tmp_path):
    cut_path, lock, stills = setup_inputs(tmp_path, with_end=True)
    out = tmp_path / "film.mp4"
    rc.main([str(cut_path), "--lock", str(lock), "--stills", str(stills), "--out", str(out)])
    return out, cut_path


def test_the_sheet_has_one_tile_per_pick_and_each_tile_is_that_frame_of_the_film(tmp_path):
    out, cut_path = film(tmp_path)
    sheet = tmp_path / "sheet.png"
    cs.main([str(out), str(cut_path), "--out", str(sheet), "--columns", "2", "--tile-width", "32"])
    img = np.asarray(Image.open(sheet).convert("RGB")).astype(int)
    assert img.shape == (36, 64, 3)                                # three picks, two columns, tiles of 32 x 18
    frames = list(iter_frames(out))
    for i, n in enumerate(cs.picks(json.loads(cut_path.read_text()))):
        want = np.asarray(Image.fromarray(frames[n]).resize((32, 18), Image.LANCZOS)).astype(int)
        tile = img[(i // 2) * 18:(i // 2) * 18 + 18, (i % 2) * 32:(i % 2) * 32 + 32]
        assert np.abs(tile - want).mean() < 2


def test_the_sheet_is_never_overwritten(tmp_path):
    out, cut_path = film(tmp_path)
    sheet = tmp_path / "sheet.jpg"
    cs.main([str(out), str(cut_path), "--out", str(sheet)])
    with pytest.raises(SystemExit) as stop:
        cs.main([str(out), str(cut_path), "--out", str(sheet)])
    assert "exists" in str(stop.value)


def test_the_strip_of_a_frame_is_the_band_round_the_line_at_full_size():
    assert cs.strip_box((1920, 1080), 0.5, 0.5, 800, 120) == (560, 480, 1360, 600)
    assert cs.strip_box((1920, 1080), 0.4, 0.5, 4000, 120) == (0, 372, 1920, 492)      # never wider than the frame


def test_with_strip_each_tile_is_the_band_round_the_line_with_the_line_marked_at_both_ends(tmp_path):
    out, cut_path = film(tmp_path)
    cut = json.loads(cut_path.read_text())
    sheet = tmp_path / "strips.png"
    cs.main([str(out), str(cut_path), "--out", str(sheet), "--columns", "2", "--strip", "8", "--strip-width", "40"])
    img = np.asarray(Image.open(sheet).convert("RGB")).astype(int)
    assert img.shape == (16, 80, 3)                                # three picks, two columns, strips of 40 x 8
    frames = list(iter_frames(out))
    h, w = frames[0].shape[:2]
    left, top, right, bottom = cs.strip_box((w, h), cut.get("line", 0.5), cut.get("centre", 0.5), 40, 8)
    for i, n in enumerate(cs.picks(cut)):
        tile = img[(i // 2) * 8:(i // 2) * 8 + 8, (i % 2) * 40:(i % 2) * 40 + 40]
        assert (tile[4, 0] == cs.MARK).all() and (tile[4, -1] == cs.MARK).all()      # the line, marked at the ends
        assert (tile[:, 12:28] == frames[n][top:bottom, left + 12:left + 28].astype(int)).all()   # the middle is untouched


def test_with_ends_the_first_and_the_last_frame_of_each_shot_are_picked():
    cut = {"shots": [{"file": "a.png", "frames": 3}, {"file": "b.png", "frames": 2}]}
    assert cs.picks(cut, ends=True) == [0, 2, 3, 4]
    assert cs.picks(dict(cut, end={"frames": 6}), ends=True) == [0, 2, 3, 4, 10]


def test_the_sheet_made_with_ends_has_the_first_and_the_last_frame_of_each_shot(tmp_path):
    out, cut_path = film(tmp_path)
    sheet = tmp_path / "ends.png"
    cs.main([str(out), str(cut_path), "--out", str(sheet), "--columns", "2", "--tile-width", "32", "--ends"])
    img = np.asarray(Image.open(sheet).convert("RGB")).astype(int)
    wanted = cs.picks(json.loads(cut_path.read_text()), ends=True)
    assert img.shape == (-(-len(wanted) // 2) * 18, 64, 3)
    frames = list(iter_frames(out))
    for i, n in enumerate(wanted):
        want = np.asarray(Image.fromarray(frames[n]).resize((32, 18), Image.LANCZOS)).astype(int)
        tile = img[(i // 2) * 18:(i // 2) * 18 + 18, (i % 2) * 32:(i % 2) * 32 + 32]
        assert np.abs(tile - want).mean() < 2
