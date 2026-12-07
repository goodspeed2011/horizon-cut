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
