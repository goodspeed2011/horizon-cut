"""tools/lay_piece.py: the score that lays stretches of a played piece on the beats of the film."""
import json
import math
import pathlib

import pytest

import lay_piece as mk

ROOT = pathlib.Path(__file__).resolve().parents[1]

FILM_BEAT = 16 / 25            # seconds: 16 frames at 25 a second
PAIRS = [("piece-v6-a.json", "sound-v6-a.json"), ("piece-v6-b.json", "sound-v6-b.json"),
         ("piece-v6-c.json", "sound-v6-c.json"), ("piece-v7.json", "sound-v7.json")]


def spec(spans, period=FILM_BEAT, first=0.1, **more):
    return {"version": 9, "note": "a test", "source": "piece.mp3", "period": period, "first": first,
            "spans": spans, **more}


def read(name):
    return json.loads((ROOT / "edits" / name).read_text(encoding="utf-8"))


def test_a_piece_at_the_tempo_of_the_film_is_not_tuned():
    assert mk.score(spec([{"film": 0, "piece": 0, "beats": 8}]))["layers"][0]["tune"] == 0


def test_a_slower_piece_is_tuned_up_and_a_faster_one_down_until_its_beat_is_the_beat_of_the_film():
    for period in (0.6521, 0.6373):
        tune = mk.score(spec([{"film": 0, "piece": 0, "beats": 8}], period=period))["layers"][0]["tune"]
        assert (tune > 0) == (period > FILM_BEAT)
        assert period / 2 ** (tune / 12) == pytest.approx(FILM_BEAT, abs=1e-5)


def test_the_stretch_at_the_start_of_the_film_begins_on_its_beat_with_nothing_before_it():
    layer = mk.score(spec([{"film": 0, "piece": 4, "beats": 8}], first=0.1))["layers"][0]
    assert layer["kind"] == "span" and layer["source"] == "piece.mp3"
    assert layer["start"] == pytest.approx(0.1 + 4 * FILM_BEAT, abs=1e-4)
    assert layer["beats"] == [0.0]
    assert layer["length"] == pytest.approx(8 * FILM_BEAT + mk.CROSS, abs=1e-4)


def test_a_later_stretch_starts_a_little_before_its_beat_and_is_laid_that_much_before_the_beat_of_the_film():
    layer = mk.score(spec([{"film": 0, "piece": 0, "beats": 8}, {"film": 8, "piece": 16, "beats": 4}]))["layers"][1]
    assert layer["start"] == pytest.approx(0.1 + 16 * FILM_BEAT - mk.LEAD, abs=1e-4)
    assert layer["beats"] == [pytest.approx(8 - mk.LEAD / FILM_BEAT, abs=1e-5)]
    assert layer["length"] == pytest.approx(4 * FILM_BEAT + mk.LEAD + mk.CROSS, abs=1e-4)


def test_a_shift_moves_the_place_a_stretch_is_taken_from():
    plain, moved = (mk.score(spec([{"film": 8, "piece": 16, "beats": 4, "shift": s}]))["layers"][0] for s in (0.0, -0.0099))
    assert moved["start"] == pytest.approx(plain["start"] - 0.0099, abs=1e-4)
    assert moved["beats"] == plain["beats"]


def test_a_stretch_cannot_start_before_the_piece_does():
    layer = mk.score(spec([{"film": 8, "piece": 0, "beats": 4}], first=0.003))["layers"][0]
    assert layer["start"] == 0.0
    assert layer["beats"] == [pytest.approx(8 - 0.003 / FILM_BEAT, abs=1e-5)]
    assert layer["length"] == pytest.approx(4 * FILM_BEAT + 0.003 + mk.CROSS, abs=1e-4)


def test_a_stretch_is_dry_unless_it_is_named_wet_and_carries_its_own_gain_and_fades():
    made = mk.score(spec([{"film": 0, "piece": 0, "beats": 8},
                          {"film": 8, "piece": 8, "beats": 4, "gain": 1.41, "wet": True, "fade_in": 0.2, "fade_out": 0.4}]))
    first, second = made["layers"]
    assert first["dry"] is True and first["gain"] == 1.0 and first["fade"] == [0.006, mk.CROSS]
    assert "dry" not in second and second["gain"] == 1.41 and second["fade"] == [0.2, 0.4]


def test_extra_layers_come_after_the_stretches_and_the_rest_of_the_score_has_defaults():
    rush = {"kind": "rush", "to_frame": 512, "length": 1.2, "band": [600, 9000], "gain": 0.12}
    made = mk.score(spec([{"film": 0, "piece": 0, "beats": 8}], extra=[rush]))
    assert made["layers"][-1] == rush and len(made["layers"]) == 2
    assert made["version"] == 9 and made["note"] == "a test"
    assert made["room"] == {"seconds": 1.6, "wet": 0.15} and made["peak_db"] == -1.0 and made["fade_out"] == 0.0
    own = mk.score(spec([{"film": 0, "piece": 0, "beats": 8}], room={"seconds": 4.5, "wet": 0.35}, peak_db=-2.0, fade_out=0.6))
    assert own["room"] == {"seconds": 4.5, "wet": 0.35} and own["peak_db"] == -2.0 and own["fade_out"] == 0.6


@pytest.mark.parametrize("piece, sound", PAIRS)
def test_the_specs_kept_in_edits_give_the_scores_kept_beside_them(piece, sound):
    assert mk.score(read(piece)) == read(sound)


@pytest.mark.parametrize("piece", [p for p, _ in PAIRS])
def test_the_beat_a_stretch_is_hung_on_falls_on_its_beat_of_the_film(piece):
    s = read(piece)
    spans = mk.score(s)["layers"][:len(s["spans"])]
    for want, layer in zip(s["spans"], spans):
        speed = 2 ** (layer["tune"] / 12)
        moment = s["first"] + want["piece"] * s["period"] + want.get("shift", 0.0)     # in the piece, seconds
        lands = layer["beats"][0] * FILM_BEAT + (moment - layer["start"]) / speed      # in the film, seconds
        assert lands == pytest.approx(want["film"] * FILM_BEAT, abs=2e-4)
        assert layer["start"] >= 0 and layer["beats"][0] >= 0                          # nothing is laid before the film
        assert math.isclose(s["period"] / speed, FILM_BEAT, abs_tol=1e-5)


def test_the_command_writes_the_score_and_will_not_write_over_one(tmp_path):
    src, out = tmp_path / "spec.json", tmp_path / "score.json"
    src.write_text(json.dumps(spec([{"film": 0, "piece": 0, "beats": 8}])), encoding="utf-8")
    mk.main([str(src), str(out)])
    assert json.loads(out.read_text(encoding="utf-8")) == mk.score(spec([{"film": 0, "piece": 0, "beats": 8}]))
    with pytest.raises(SystemExit):
        mk.main([str(src), str(out)])


def test_another_film_beat_can_be_named():
    made = mk.score(spec([{"film": 0, "piece": 0, "beats": 8}], period=0.5), film_beat=12 / 24)
    assert made["layers"][0]["tune"] == 0
