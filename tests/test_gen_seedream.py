import pathlib

import pytest

from gen_seedream import ENDPOINT, out_path, payload
from prompt_sheet import compose

ENTRY = {"id": "01-jar", "name_ko": "항아리", "name_en": "jar", "kind": "still", "subject": "A round jar.",
         "arc": "the shoulder of the jar", "below": "white glaze", "above": "a grey wall", "light": "Soft light.",
         "avoid": ["a vase"], "recognise": "the mouth rim"}


def test_the_request_sends_the_same_prompt_as_the_sheet_at_the_largest_16_9_size():
    p = payload(ENTRY)
    assert p["prompt"] == compose(ENTRY)
    assert p["image_size"] == {"width": 3840, "height": 2160}
    assert p["image_size"]["width"] * p["image_size"]["height"] <= 8294400
    assert p["num_images"] == 1 and p["output_format"] == "png" and p["watermark"] is False


def test_the_endpoint_is_the_text_to_image_model_that_was_quoted():
    assert ENDPOINT == "bytedance/seedream/v5.5/text-to-image"


def test_the_first_picture_is_named_after_the_subject_and_the_model(tmp_path):
    assert out_path(tmp_path, "01-jar") == tmp_path / "01-jar-seedream.png"


def test_a_taken_name_gets_the_next_letter_and_nothing_is_overwritten(tmp_path):
    (tmp_path / "01-jar-seedream.png").write_bytes(b"x")
    (tmp_path / "01-jar-seedream-b.png").write_bytes(b"x")
    assert out_path(tmp_path, "01-jar") == tmp_path / "01-jar-seedream-c.png"


def test_the_request_uses_the_wording_of_the_list_it_comes_from():
    assert payload(ENTRY, version=1)["prompt"] == compose(ENTRY, version=1)
    assert payload(ENTRY, version=2)["prompt"] == compose(ENTRY, version=2)
