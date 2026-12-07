"""Continuing a flat backdrop upward, for pictures whose arc sits high in the frame."""
import json
import subprocess
import sys

import numpy as np
import pytest
from PIL import Image

import backdrop


def grainy(h=120, w=200, level=200.0, noise=6.0, seed=1):
    rng = np.random.default_rng(seed)
    return np.clip(level + rng.normal(0, noise, (h, w, 1)) * np.ones((1, 1, 3)), 0, 255)


def as_image(a):
    return Image.fromarray(np.rint(a).astype(np.uint8))


def test_no_extension_returns_the_picture_itself():
    img = as_image(grainy())
    assert backdrop.extend_top(img, 0) is img


def test_the_picture_itself_is_untouched_below_the_new_rows():
    img = as_image(grainy())
    out = np.asarray(backdrop.extend_top(img, 50, 40))
    assert out.shape == (170, 200, 3)
    assert (out[50:] == np.asarray(img)).all()


def test_a_perfectly_flat_backdrop_stays_flat():
    img = Image.new("RGB", (200, 120), (30, 60, 140))
    out = np.asarray(backdrop.extend_top(img, 50, 40))
    assert (out[:50] == (30, 60, 140)).all()


def test_the_new_rows_carry_the_grain_of_the_backdrop_and_do_not_streak():
    out = np.asarray(backdrop.extend_top(as_image(grainy()), 60, 40)).astype(float)[..., 0]
    new, old = out[:60], out[60:100]
    assert new.std(axis=0).mean() > 0.6 * old.std(axis=0).mean()   # a column of new rows varies like an old one
    assert abs(new.mean() - old.mean()) < 1.5


def test_nothing_of_the_subject_is_copied_into_the_new_rows():
    a = grainy()
    a[45:] = 20.0                                                  # the subject starts at row 45
    out = np.asarray(backdrop.extend_top(as_image(a), 100, 30)).astype(float)
    assert out[:100].min() > 150                                   # 100 new rows from a band of 30, still all backdrop


def test_a_backdrop_that_darkens_downward_is_continued_at_its_top_tone():
    a = np.ones((120, 200, 3)) * (200.0 - np.arange(120))[:, None, None]
    out = np.asarray(backdrop.extend_top(as_image(a), 60, 60)).astype(float)
    assert np.abs(out[:60].mean(axis=(1, 2)) - 200).max() < 5      # a mirror image would fall to 140


def test_the_command_writes_only_the_pictures_the_recipe_extends_and_never_overwrites(tmp_path):
    stills, out = tmp_path / "stills", tmp_path / "extended"
    stills.mkdir()
    as_image(grainy()).save(stills / "high.png")
    as_image(grainy(seed=2)).save(stills / "middle.png")
    recipe = tmp_path / "lock.json"
    recipe.write_text(json.dumps({"pictures": [
        {"file": "high.png", "pad_top": 30, "pad_band": 20, "crop": {"x": 0, "y": 0, "w": 160, "h": 90}},
        {"file": "middle.png", "pad_top": 0, "crop": {"x": 0, "y": 0, "w": 160, "h": 90}}]}))
    cmd = [sys.executable, "tools/backdrop.py", str(recipe), "--stills", str(stills), "--out", str(out)]
    first = subprocess.run(cmd, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    assert [p.name for p in out.iterdir()] == ["high.png"]
    assert Image.open(out / "high.png").size == (200, 150)
    again = subprocess.run(cmd, capture_output=True, text=True)
    assert again.returncode != 0 and "exists" in again.stderr


def test_a_patch_of_light_at_the_top_edge_fades_out_instead_of_running_up_as_a_stripe():
    bump = 40.0 * np.exp(-0.5 * ((np.arange(400) - 200) / 15.0) ** 2)
    a = (150.0 + bump)[None, :, None] * np.ones((120, 1, 3))
    out = np.asarray(backdrop.extend_top(as_image(a), 150, 60)).astype(float)[..., 0]
    near, far = out[149], out[0]                                   # next to the old top, and furthest from it
    assert near[200] - near[40] > 30
    assert far[200] - far[40] < 12
