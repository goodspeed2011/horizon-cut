import base64

import pytest

from gen_video import MODELS, data_uri, motion_prompt, out_path, request, video_url

URI = "data:image/png;base64,AAAA"


def test_the_cheap_model_is_asked_for_four_silent_seconds_at_full_hd():
    endpoint, payload, units = request("veo-lite", "Steam rises.", URI)
    assert endpoint == "fal-ai/veo3.1/lite/image-to-video"
    assert payload == {"prompt": "Steam rises.", "image_url": URI, "duration": "4s", "resolution": "1080p",
                       "aspect_ratio": "16:9", "generate_audio": False}
    assert units == 4                                   # priced per second


def test_kling_flash_takes_its_start_frame_under_another_name_and_three_seconds():
    endpoint, payload, units = request("kling-flash", "Steam rises.", URI)
    assert endpoint == "kling/v4/flash/image-to-video"
    assert payload == {"prompt": "Steam rises.", "start_image_url": URI, "duration": 3, "resolution": "720p"}
    assert units == 3


def test_seedance_flash_is_priced_by_thousand_tokens_of_a_720p_clip():
    endpoint, payload, units = request("seedance-flash", "Steam rises.", URI)
    assert endpoint == "bytedance/seedance-2.5/flash/image-to-video"
    assert payload["image_url"] == URI and payload["duration"] == "4" and payload["resolution"] == "720p"
    assert payload["generate_audio"] is False
    assert units == pytest.approx(1280 * 720 * 4 * 24 / 1024 / 1000)   # 86.4


def test_a_longer_clip_can_be_asked_for_where_the_model_allows_it():
    assert request("veo-lite", "x", URI, seconds=6)[1]["duration"] == "6s"
    assert request("veo-lite", "x", URI, seconds=6)[2] == 6
    assert request("kling-flash", "x", URI, seconds=5)[1]["duration"] == 5
    with pytest.raises(ValueError, match="veo-lite"):
        request("veo-lite", "x", URI, seconds=5)


def test_an_unknown_model_is_refused_by_name():
    with pytest.raises(ValueError, match="sora"):
        request("sora", "x", URI)
    assert set(MODELS) == {"veo-lite", "kling-flash", "seedance-flash", "seedance-720p", "happy-wan-720p"}


def test_the_full_seedance_model_is_counted_at_the_price_its_page_gives_for_720p():
    endpoint, payload, units = request("seedance-720p", "Steam rises.", URI)
    assert endpoint == "bytedance/seedance-2.5/us/image-to-video"
    assert payload == {"prompt": "Steam rises.", "image_url": URI, "duration": "4", "resolution": "720p",
                       "generate_audio": False}
    assert units * 0.0214 == pytest.approx(4 * 0.473)             # $1.89 for four seconds
    assert units > 1280 * 720 * 4 * 24 / 1024 / 1000              # never less than the frame itself comes to
    assert request("seedance-720p", "x", URI, end_uri=URI)[1]["end_image_url"] == URI


def test_happy_wan_makes_two_silent_seconds_at_720p_and_a_second_counts_as_two_listed_ones():
    endpoint, payload, units = request("happy-wan-720p", "Steam rises.", URI)
    assert endpoint == "alibaba/happy-wan/image-to-video"
    assert payload == {"prompt": "Steam rises.", "start_image_url": URI, "duration": 2, "resolution": "720p",
                       "aspect_ratio": "16:9", "audio": False}
    assert units == 4                 # the listed price is the second at 480p; 720p is billed at twice that
    assert request("happy-wan-720p", "x", URI, seconds=5)[2] == 10
    with pytest.raises(ValueError, match="happy-wan-720p"):
        request("happy-wan-720p", "x", URI, seconds=1)


def test_the_start_frame_can_be_given_as_the_end_frame_where_the_model_takes_one():
    _, payload, units = request("happy-wan-720p", "Steam rises.", URI, end_uri=URI)
    assert payload["start_image_url"] == URI and payload["end_image_url"] == URI
    assert units == 4                                   # the end frame costs nothing more
    with pytest.raises(ValueError, match="veo-lite takes no end frame"):
        request("veo-lite", "x", URI, end_uri=URI)


def test_every_motion_prompt_ends_with_the_rules_that_hold_for_all_shots():
    p = motion_prompt({"id": "h10", "motion": "Steam rises and the noodles sway."}, "The camera does not move.")
    assert p == "Steam rises and the noodles sway. The camera does not move."
    assert motion_prompt({"id": "h10", "motion": "Steam rises. "}, "") == "Steam rises."


def test_the_start_frame_travels_inside_the_request(tmp_path):
    f = tmp_path / "a.png"; f.write_bytes(b"\x89PNG")
    assert data_uri(f) == "data:image/png;base64," + base64.b64encode(b"\x89PNG").decode()
    g = tmp_path / "a.jpg"; g.write_bytes(b"\xff\xd8")
    assert data_uri(g).startswith("data:image/jpeg;base64,")


def test_clips_are_named_after_shot_and_model_and_never_overwritten(tmp_path):
    assert out_path(tmp_path, "h10-ramyeon", "veo-lite") == tmp_path / "h10-ramyeon-veo-lite.mp4"
    (tmp_path / "h10-ramyeon-veo-lite.mp4").write_bytes(b"x")
    assert out_path(tmp_path, "h10-ramyeon", "veo-lite") == tmp_path / "h10-ramyeon-veo-lite-b.mp4"


def test_the_clip_address_is_read_from_the_answer():
    assert video_url({"video": {"url": "https://x/y.mp4"}}) == "https://x/y.mp4"
    with pytest.raises(KeyError):
        video_url({"images": []})
