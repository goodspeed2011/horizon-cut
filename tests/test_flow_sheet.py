"""tools/flow_sheet.py: slide, turn and zoom fitted to patch moves."""
import json
import math

import numpy as np
import pytest

import flow_sheet as fs
from synth import blocks


def test_a_patch_moved_by_a_few_pixels_is_measured():
    big = blocks(w=200, h=200, size=4).astype(np.float32).mean(axis=2)
    a = big[50:50 + fs.PATCH, 50:50 + fs.PATCH]
    b = big[50 - 3:50 - 3 + fs.PATCH, 50 + 5:50 + 5 + fs.PATCH]    # content moved 5 left and 3 down
    dx, dy, conf = fs.shift_between(a, b)
    assert dx == pytest.approx(-5, abs=0.5) and dy == pytest.approx(3, abs=0.5) and conf > 1


def test_a_flat_patch_gives_no_reading():
    flat = np.full((fs.PATCH, fs.PATCH), 100, np.float32)
    assert fs.shift_between(flat, flat) == (0.0, 0.0, 0.0)


def test_a_slide_a_turn_and_a_zoom_are_recovered_from_point_moves():
    pts = [(x, y) for x in range(-200, 201, 50) for y in range(-100, 101, 50)]
    zoom, turn, tx, ty = 1.02, math.radians(0.5), 3.0, -1.0
    a, b = zoom * math.cos(turn) - 1, zoom * math.sin(turn)
    moves = [(tx + a * x - b * y, ty + b * x + a * y) for x, y in pts]
    moves[0] = (40.0, 40.0)                                       # one bad patch is dropped
    r = fs.fit(pts, moves, [1.0] * len(pts))
    assert r["tx"] == pytest.approx(tx, abs=0.05) and r["ty"] == pytest.approx(ty, abs=0.05)
    assert r["zoom"] == pytest.approx(zoom, abs=1e-4) and r["turn_deg"] == pytest.approx(0.5, abs=0.01)
    assert r["used"] == len(pts) - 1


def test_shots_are_read_from_pairs_objects_or_an_edit_list(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps([[0, 10], [10, 30]]))
    assert fs.read_shots(p, 25) == [(0, 10), (10, 25)]
    p.write_text(json.dumps([{"start_frame": 0, "end_frame": 8}, {"start_frame": 8, "end_frame": 20}]))
    assert fs.read_shots(p, 100) == [(0, 8), (8, 20)]
    p.write_text(json.dumps({"shots": [{"frames": 16}, {"frames": 32}, {"frames": 16}]}))
    assert fs.read_shots(p, 40) == [(0, 16), (16, 40)]


def test_a_film_narrower_than_the_reading_width_is_read_at_its_own_width(tmp_path):
    import shutil
    import subprocess
    if not shutil.which("ffmpeg"):
        pytest.skip("needs ffmpeg")
    film = tmp_path / "small.mkv"
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i", "testsrc=duration=0.8:rate=25:size=320x180",
                    "-c:v", "ffv1", str(film)], check=True)
    (tmp_path / "shots.json").write_text(json.dumps([[0, 10], [10, 20]]))
    fs.main([str(film), str(tmp_path / "shots.json"), str(tmp_path / "flow")])
    saved = json.loads((tmp_path / "flow.json").read_text(encoding="utf-8"))
    assert [s["frames"] for s in saved["shots"]] == [10, 10]
    assert (tmp_path / "flow-1.jpg").exists()
    with pytest.raises(SystemExit):
        fs.main([str(film), str(tmp_path / "shots.json"), str(tmp_path / "flow")])
