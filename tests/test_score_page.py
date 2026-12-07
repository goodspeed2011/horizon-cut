import json
import threading
import urllib.error
import urllib.request

import numpy as np
import pytest
from PIL import Image

from score_page import blind_order, list_candidates, load_scores, make_server, save_score

SUBJECTS = [{"id": "01-jar", "name_ko": "달항아리", "name_en": "moon jar", "kind": "still"},
            {"id": "02-roof", "name_ko": "초가", "name_en": "thatched roof", "kind": "still"},
            {"id": "12-roof-tile", "name_ko": "기와", "name_en": "roof tile", "kind": "still"}]


def picture(folder, name):
    Image.fromarray(np.zeros((4, 6, 3), np.uint8)).save(folder / name)


@pytest.fixture
def folder(tmp_path):
    f = tmp_path / "candidates"
    f.mkdir()
    for name in ("01-jar.png", "01-jar-b.png", "02-roof.jpg", "12-roof-tile.png", "stray.png", "notes.txt"):
        if name.endswith(".txt"):
            (f / name).write_text("x")
        else:
            picture(f, name)
    return f


def test_pictures_are_matched_to_their_subject_by_file_name(folder):
    got = {c["file"]: c for c in list_candidates(folder, SUBJECTS)}
    assert set(got) == {"01-jar.png", "01-jar-b.png", "02-roof.jpg", "12-roof-tile.png", "stray.png"}
    assert got["01-jar.png"]["id"] == "01-jar" and got["01-jar-b.png"]["id"] == "01-jar"
    assert got["01-jar-b.png"]["name_ko"] == "달항아리"
    assert got["12-roof-tile.png"]["id"] == "12-roof-tile"
    assert got["stray.png"]["id"] is None


def test_the_order_is_shuffled_the_same_way_every_time_and_keeps_every_picture():
    files = [f"{i:02d}-x.png" for i in range(30)]
    a = blind_order(files, seed=7)
    assert a == blind_order(list(reversed(files)), seed=7)
    assert sorted(a) == sorted(files) and a != sorted(files)
    assert a != blind_order(files, seed=8)


def test_a_score_is_kept_in_the_file_and_a_later_one_replaces_it(tmp_path):
    path = tmp_path / "scores" / "v1.json"
    assert load_scores(path) == {}
    save_score(path, "01-jar.png", score=4, wrong=False, note="")
    save_score(path, "02-roof.jpg", score=2, wrong=True, note="eaves turn up")
    save_score(path, "01-jar.png", score=5, wrong=False, note="keep")
    got = load_scores(path)
    assert got["01-jar.png"]["score"] == 5 and got["01-jar.png"]["note"] == "keep"
    assert got["02-roof.jpg"]["wrong"] is True and got["02-roof.jpg"]["note"] == "eaves turn up"
    assert json.loads(path.read_text(encoding="utf-8")) == got


def test_a_score_outside_0_to_5_is_refused(tmp_path):
    with pytest.raises(ValueError):
        save_score(tmp_path / "s.json", "01-jar.png", score=6, wrong=False, note="")
    with pytest.raises(ValueError):
        save_score(tmp_path / "s.json", "01-jar.png", score="3", wrong=False, note="")


@pytest.fixture
def site(folder, tmp_path):
    scores = tmp_path / "scores.json"
    server = make_server(folder, SUBJECTS, scores, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}", scores
    server.shutdown()
    server.server_close()


def get(url):
    with urllib.request.urlopen(url) as r:
        return r.status, r.headers.get("Content-Type"), r.read()


def test_the_page_lists_the_pictures_and_serves_them(site):
    base, _ = site
    status, kind, body = get(base + "/")
    assert status == 200 and kind.startswith("text/html")
    status, _, body = get(base + "/api/candidates")
    data = json.loads(body)
    assert {c["file"] for c in data["candidates"]} == {"01-jar.png", "01-jar-b.png", "02-roof.jpg",
                                                       "12-roof-tile.png", "stray.png"}
    status, kind, body = get(base + "/img/01-jar.png")
    assert status == 200 and kind == "image/png" and body[:4] == b"\x89PNG"


def test_a_score_sent_from_the_page_is_saved(site):
    base, scores = site
    req = urllib.request.Request(base + "/api/score", method="POST",
                                 data=json.dumps({"file": "02-roof.jpg", "score": 3, "wrong": True,
                                                  "note": "처마"}).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        assert r.status == 200
    assert load_scores(scores)["02-roof.jpg"]["score"] == 3
    _, _, body = get(base + "/api/candidates")
    assert json.loads(body)["scores"]["02-roof.jpg"]["note"] == "처마"


def test_only_pictures_of_the_folder_can_be_fetched_or_scored(site, folder):
    base, scores = site
    (folder.parent / "secret.png").write_bytes(b"x")
    for path in ("/img/..%2Fsecret.png", "/img/notes.txt", "/img/missing.png"):
        with pytest.raises(urllib.error.HTTPError) as e:
            get(base + path)
        assert e.value.code == 404
    req = urllib.request.Request(base + "/api/score", method="POST",
                                 data=json.dumps({"file": "../secret.png", "score": 3, "wrong": False,
                                                  "note": ""}).encode())
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(req)
    assert e.value.code == 400 and load_scores(scores) == {}
