import pytest

from gen_music import ENDPOINT, audio_url, endpoint, out_path, payload, units


def test_the_request_is_the_prompt_of_the_stem_and_nothing_else():
    assert payload({"id": "bed", "prompt": "A low drone."}) == {"prompt": "A low drone."}
    assert endpoint({"id": "bed", "prompt": "A low drone."}) == ENDPOINT == "fal-ai/lyria3"
    assert units({"id": "bed", "prompt": "A low drone."}) == 1


def test_a_stem_may_name_its_own_model_its_request_and_the_units_it_is_priced_by():
    plan = {"composition_plan": {"chunks": [{"text": "[Intro]", "duration_ms": 5120, "positive_styles": ["solo zither"]}]}}
    stem = {"id": "piece", "endpoint": "elevenlabs/music/v2.5", "units": 0.4653, "request": plan}
    assert endpoint(stem) == "elevenlabs/music/v2.5" and units(stem) == 0.4653
    assert payload(stem) == plan
    assert payload({"prompt": "A piece.", "request": {"force_instrumental": True}}) == {"prompt": "A piece.", "force_instrumental": True}


def test_a_stem_is_named_after_its_id_and_never_overwritten(tmp_path):
    assert out_path(tmp_path, "bed") == tmp_path / "bed.mp3"
    (tmp_path / "bed.mp3").write_bytes(b"x")
    assert out_path(tmp_path, "bed") == tmp_path / "bed-b.mp3"


def test_the_address_of_the_sound_is_read_from_the_answer():
    assert audio_url({"audio": {"url": "https://x/y.mp3"}, "lyrics": "Caption: ..."}) == "https://x/y.mp3"
    with pytest.raises(KeyError):
        audio_url({"video": {}})
