import pytest

from prompt_sheet import check, compose, sheet


def entry(**over):
    e = {"id": "01-jar", "name_ko": "달항아리", "name_en": "moon jar", "kind": "still",
         "subject": "A plain white jar.", "arc": "the shoulder of the jar",
         "below": "the white body of the jar", "above": "a dark grey wall",
         "light": "Soft daylight from one side.", "avoid": ["a painted pattern", "a lid"],
         "recognise": "the short mouth rim on top of the jar and the jar standing on a wooden floor"}
    e.update(over)
    return e


def test_the_prompt_says_what_the_thing_is_and_where_its_arc_goes():
    p = compose(entry(), version=2)
    assert p.startswith("A plain white jar.")
    assert "the shoulder of the jar" in p
    assert "at the horizontal centre" in p and "half the picture height" in p
    assert "Everything below the arc is the white body of the jar." in p
    assert "Everything above the arc is a dark grey wall" in p
    assert "Soft daylight from one side." in p


def test_every_prompt_forbids_writing_in_the_picture():
    assert "No text, letters, numbers, logos, signs, captions or watermarks" in compose(entry())
    assert "No text, letters, numbers, logos, signs, captions or watermarks" in compose(entry(avoid=[]))


def test_people_are_kept_out_unless_the_entry_allows_a_distant_figure():
    assert "No people." in compose(entry())
    p = compose(entry(people="One tiny walker, far away, face not visible."))
    assert "No people." not in p and "One tiny walker, far away, face not visible." in p


def test_things_to_avoid_are_listed_and_left_out_when_there_are_none():
    assert "Avoid: a painted pattern; a lid." in compose(entry())
    assert "Avoid" not in compose(entry(avoid=[]))


def test_the_sheet_gives_each_subject_its_file_name_and_prompt_in_order():
    data = {"version": 1, "subjects": [entry(), entry(id="02-roof", name_ko="초가", name_en="thatched roof",
                                                      subject="A straw roof.")]}
    text = sheet(data)
    assert text.index("01-jar.png") < text.index("02-roof.png")
    assert text.count(compose(entry(), version=1)) == 1
    assert "달항아리" in text and "thatched roof" in text


def test_two_subjects_may_not_share_an_id_and_ids_must_be_safe_file_names():
    with pytest.raises(ValueError, match="01-jar"):
        check({"subjects": [entry(), entry()]})
    with pytest.raises(ValueError, match="file name"):
        check({"subjects": [entry(id="01 jar/한")]})
    check({"subjects": [entry(), entry(id="02-roof")]})


def test_list_v2_keeps_what_makes_the_subject_recognisable_in_the_picture():
    p = compose(entry(), version=2)
    assert "recognised at a glance" in p
    assert "the short mouth rim on top of the jar and the jar standing on a wooden floor" in p
    assert "so close" not in p


def test_list_v2_asks_for_a_high_end_look_and_for_what_is_true_of_korea():
    p = compose(entry(), version=2)
    assert "high-end" in p and "no stock-photo look" in p
    assert "accurate to Korea" in p


def test_list_v1_prompts_stay_as_they_were_written():
    p = compose(entry(), version=1)
    assert "frame it so close that the shoulder of the jar becomes" in p
    assert "recognised at a glance" not in p and "high-end" not in p


def test_a_v2_list_without_the_recognisable_features_of_a_subject_is_refused():
    e = entry(); del e["recognise"]
    with pytest.raises(ValueError, match="recognise"):
        check({"version": 2, "subjects": [e]})
    check({"version": 1, "subjects": [e]})


def test_the_sheet_uses_the_wording_of_its_own_list_version():
    assert "recognised at a glance" in sheet({"version": 2, "subjects": [entry()]})
    assert "recognised at a glance" not in sheet({"version": 1, "subjects": [entry()]})


def test_list_v3_frames_the_subject_as_a_moon_rising_from_the_bottom_edge():
    p = compose(entry(), version=3)
    assert "like a huge moon rising from the bottom edge" in p
    assert "at the horizontal centre, at about half the picture height" in p
    assert "two thirds of the picture width" in p
    assert "horizon of a small planet" not in p
    assert "Inside the arc: the white body of the jar." in p
    assert "Above and beside the arc: a dark grey wall" in p
    assert "the short mouth rim on top of the jar and the jar standing on a wooden floor" in p
    assert "high-end" in p and "accurate to Korea" in p


def test_list_v2_prompts_stay_as_they_were_written():
    p = compose(entry(), version=2)
    assert "like the horizon of a small planet" in p and "moon rising" not in p


def test_a_v3_list_without_the_recognisable_features_of_a_subject_is_refused():
    e = entry(); del e["recognise"]
    with pytest.raises(ValueError, match="recognise"):
        check({"version": 3, "subjects": [e]})


def test_list_v4_frames_the_subject_as_a_horizon_across_the_whole_frame():
    p = compose(entry(), version=4)
    assert "becomes the horizon of the picture" in p
    assert "crosses the whole width of the frame" in p
    assert "at the horizontal centre, at about half the picture height" in p
    assert "runs out of the picture through the left and right edges" in p
    assert "moon rising" not in p
    assert "Below the arc, filling the lower part of the picture: the white body of the jar." in p
    assert "Above the arc: a dark grey wall." in p
    assert "the short mouth rim on top of the jar and the jar standing on a wooden floor" in p


def test_list_v4_asks_for_a_film_still_and_refuses_the_studio_look():
    p = compose(entry(), version=4)
    assert "35 mm" in p and "film grain" in p and "shallow depth of field" in p
    assert "no studio backdrop" in p and "accurate to Korea" in p
    assert "high-end editorial photograph" not in p


def test_a_v4_entry_can_name_its_own_look_such_as_a_painting():
    p = compose(entry(look="A folk painting in mineral pigment on old paper, reproduced flat."), version=4)
    assert "A folk painting in mineral pigment on old paper, reproduced flat." in p
    assert "35 mm" not in p
    assert "accurate to Korea" in p


def test_a_v4_entry_says_what_is_happening_in_the_picture():
    p = compose(entry(moment="Steam rises from the jar."), version=4)
    assert "Steam rises from the jar." in p
    assert p.index("Steam rises from the jar.") > p.index("Above the arc")


def test_list_v4_never_shows_a_face_even_where_hands_are_allowed():
    assert "No face of any person" in compose(entry(), version=4)
    p = compose(entry(people="Only two hands in red rubber gloves."), version=4)
    assert "Only two hands in red rubber gloves." in p and "No people." not in p
    assert "No face of any person" in p
    assert "No face of any person" not in compose(entry(), version=3)


def test_list_v3_prompts_stay_as_they_were_written():
    p = compose(entry(moment="Steam rises.", look="A painting."), version=3)
    assert "like a huge moon rising from the bottom edge" in p and "high-end" in p
    assert "Steam rises." not in p and "A painting." not in p


def test_the_latest_wording_is_list_v4():
    assert compose(entry()) == compose(entry(), version=4)
