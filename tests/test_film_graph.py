import pytest

import film_graph as fg


def cut(**more):
    base = {"fps": 25, "size": [1920, 1080],
            "shots": [{"id": "a", "frames": 31, "from": 40, "clip": "a-veo.mp4"},
                      {"id": "b", "frames": 6, "from": 12, "clip": "b-veo.mp4"},
                      {"id": "end", "frames": 103, "from": 5, "clip": "end-veo.mp4"}]}
    base.update(more)
    return base


def test_a_shot_is_a_run_of_clip_frames_played_frame_for_frame_at_the_film_rate():
    assert fg.shot_chain("main", "vout", 12, 6, 25) == "[main]trim=start_frame=12:end_frame=18,setpts=expr=N/(25*TB),fps=fps=25[vout]"


def test_all_shots_share_one_graph_and_each_brings_its_own_frames():
    g = fg.shot_jobs(cut())
    assert g["filters"] == ("[main]trim=start_frame=0:end_frame=1,setpts=expr=N/(25*TB),fps=fps=25,"
                            "crop=w=1920:h=1080:x=0:y=0,scale=w=1920:h=1080:flags=lanczos,format=pix_fmts=yuv420p[vout]")
    assert [i["clip"] for i in g["items"]] == ["a-veo.mp4", "b-veo.mp4", "end-veo.mp4"]
    assert g["items"][0] == {"id": "a", "clip": "a-veo.mp4", "params": {"trim.start_frame": 40, "trim.end_frame": 71}}
    assert g["last"] is None


def test_a_shot_can_take_a_part_of_its_clip_and_fill_the_frame_with_it():
    c = cut()
    c["shots"][1]["crop"] = {"w": 1632, "h": 918, "x": 97, "y": 0}
    items = fg.shot_jobs(c)["items"]
    assert items[1]["params"] == {"trim.start_frame": 12, "trim.end_frame": 18,
                                  "crop.w": 1632, "crop.h": 918, "crop.x": 97, "crop.y": 0}
    assert "crop.w" not in items[0]["params"]


def test_the_end_can_dissolve_into_the_frames_before_the_first_shot_so_the_film_loops():
    g = fg.shot_jobs(cut(loop={"frames": 30}))
    assert [i["id"] for i in g["items"]] == ["a", "b"]                 # the last shot has a graph of its own
    last = g["last"]
    assert last["id"] == "end" and last["clip"] == "end-veo.mp4" and last["inputs"] == {"tail": "a-veo.mp4"}
    f = last["filters"]
    assert "[main]trim=start_frame=5:end_frame=108,setpts=expr=N/(25*TB),fps=fps=25[e]" in f
    assert "[tail]trim=start_frame=10:end_frame=40,setpts=expr=N/(25*TB),fps=fps=25[tl]" in f   # the 30 frames before frame 40
    assert f.endswith("[e][tl]xfade=transition=fade:duration=1.2:offset=2.92,format=pix_fmts=yuv420p[vout]")   # (103 - 30) / 25


def test_in_the_loop_each_of_the_two_clips_keeps_its_own_crop():
    c = cut(loop={"frames": 30})
    c["shots"][0]["crop"] = {"w": 1900, "h": 1068, "x": 10, "y": 6}
    f = fg.shot_jobs(c)["last"]["filters"]
    assert "fps=fps=25[e]" in f
    assert "fps=fps=25,crop=w=1900:h=1068:x=10:y=6,scale=w=1920:h=1080:flags=lanczos[tl]" in f


def test_the_loop_needs_enough_frames_before_the_first_shot():
    with pytest.raises(ValueError, match="before"):
        fg.shot_jobs(cut(loop={"frames": 60}))


def test_a_shot_without_its_first_clip_frame_is_refused():
    c = cut()
    del c["shots"][1]["from"]
    with pytest.raises(ValueError, match="b"):
        fg.shot_jobs(c)


def test_two_shots_cannot_come_from_one_clip_in_the_same_job():
    c = cut()
    c["shots"][1]["clip"] = "a-veo.mp4"
    with pytest.raises(ValueError, match="a-veo.mp4"):
        fg.shot_jobs(c)


def test_lettering_goes_over_the_joined_film_and_grain_over_everything():
    f = fg.finish(titles=True, grain=8)
    assert f == "[main][titles]overlay=format=auto:eof_action=pass,noise=c0s=8:c0f=t+u,format=pix_fmts=yuv420p[vout]"
    assert fg.finish(titles=False, grain=8) == "[main]noise=c0s=8:c0f=t+u,format=pix_fmts=yuv420p[vout]"
    assert fg.finish(titles=True, grain=0) == "[main][titles]overlay=format=auto:eof_action=pass,format=pix_fmts=yuv420p[vout]"


def test_every_option_is_named_because_the_job_takes_no_positional_ones():
    c = cut(loop={"frames": 30})
    c["shots"][0]["crop"] = {"w": 1632, "h": 918, "x": 97, "y": 0}
    g = fg.shot_jobs(c)
    for graph in (g["filters"], g["last"]["filters"], fg.finish(True, 8)):
        for step in graph.replace(";", ",").split(","):
            body = step.split("]")[-1].split("[")[0]
            if body:
                assert "=" in body and "=" in body.split("=", 1)[1], step


def test_the_written_document_has_the_shots_the_last_shot_and_the_finish_side_by_side():
    d = fg.document(cut(loop={"frames": 30}), titles=True, grain=8)
    assert sorted(d) == ["finish", "last", "own", "shots"]
    assert sorted(d["shots"]) == ["filters", "items"] and len(d["shots"]["items"]) == 2
    assert d["last"]["id"] == "end" and d["finish"].startswith("[main][titles]overlay")


def test_a_grade_keeps_video_black_and_white_where_they_are():
    n = fg.grade_numbers({"lift": 1.3, "colour": 1.05, "edges": 0.4})
    assert n["eq.gamma"] == 1.3 and n["eq.saturation"] == 1.05 and n["vignette.angle"] == 0.4

    def through(code):                                    # what ffmpeg's eq does to one stored number
        v = n["eq.contrast"] * (code / 255 - 0.5) + 0.5 + n["eq.brightness"]
        return 255 * v ** (1 / n["eq.gamma"])
    assert through(16) == pytest.approx(16, abs=0.05)
    assert through(235) == pytest.approx(235, abs=0.05)
    assert through(126) > 140                             # the middle is raised


def test_no_grade_is_no_change():
    n = fg.grade_numbers({})
    assert n == {"vignette.angle": 0.0, "eq.gamma": 1.0, "eq.contrast": 1.0, "eq.brightness": 0.0, "eq.saturation": 1.0}


def test_graded_shots_bring_their_grade_to_the_shared_graph():
    c = cut()
    c["shots"][1]["grade"] = {"lift": 1.2, "edges": 0.5}
    g = fg.shot_jobs(c)
    assert ",vignette=angle=0,eq=gamma=1:contrast=1:brightness=0:saturation=1,format=pix_fmts=yuv420p[vout]" in g["filters"]
    assert g["items"][1]["params"]["eq.gamma"] == 1.2 and g["items"][1]["params"]["vignette.angle"] == 0.5
    assert "eq.gamma" not in g["items"][0]["params"]      # an ungraded shot runs through the neutral numbers
    assert "vignette" not in fg.shot_jobs(cut())["filters"]


def test_a_pushed_shot_has_a_graph_of_its_own_and_grows_about_its_point():
    c = cut()
    c["shots"][1]["push"] = {"per_second": 0.05, "x": 0.48}
    g = fg.shot_jobs(c)
    assert [i["id"] for i in g["items"]] == ["a", "end"]
    assert [o["id"] for o in g["own"]] == ["b"] and g["own"][0]["clip"] == "b-veo.mp4"
    f = g["own"][0]["filters"]
    assert f.startswith("[main]trim=start_frame=12:end_frame=18,setpts=expr=N/(25*TB),fps=fps=25,format=pix_fmts=yuv444p,"
                        "scale=w=3840:h=2160:flags=lanczos,zoompan=z=1+0.002*on:x=0.48*iw*(1-1/zoom):y=0.5*ih*(1-1/zoom)"
                        ":d=1:s=1920x1080:fps=25")
    assert f.endswith(",format=pix_fmts=yuv420p[vout]")


def test_in_a_loop_the_push_of_the_first_shot_starts_in_the_frames_before_it():
    c = cut(loop={"frames": 30})
    c["shots"][0]["push"] = {"per_second": 0.1}
    c["shots"][0]["grade"] = {"edges": 0.3}
    g = fg.shot_jobs(c)
    tail = [part for part in g["last"]["filters"].split(";") if part.startswith("[tail]")][0]
    assert "zoompan=z=1+0.004*on" in tail and "vignette=angle=0.3" in tail      # the 30 frames before: from 1
    assert "zoompan=z=1.12+0.004*on" in g["own"][0]["filters"]                  # the shot: on from 1 + 30 * 0.004
    assert g["own"][0]["filters"].index("zoompan") < g["own"][0]["filters"].index("vignette")   # the dark edges stay put


def test_the_last_shot_can_be_pushed_and_graded_too():
    c = cut(loop={"frames": 30})
    c["shots"][2]["push"] = {"per_second": 0.025}
    c["shots"][2]["grade"] = {"lift": 0.95}
    main = fg.shot_jobs(c)["last"]["filters"].split(";")[0]
    assert "zoompan=z=1+0.001*on" in main and "eq=gamma=0.95" in main



def turned(**turn):
    c = cut()
    c["shots"][1].update(frames=32, push={"per_second": 0.05, "from": 1.05},
                         turn=dict({"per_second": 80, "circle": [958.4, 536.9, 2034.9], "lead": 0.4}, **turn))
    return c


def between(text, first, last):
    return text.split(first, 1)[1].split(last, 1)[0]


def test_a_push_can_start_from_a_picture_already_enlarged():
    c = cut()
    c["shots"][1]["push"] = {"per_second": 0.05, "from": 1.05}
    assert "zoompan=z=1.05+0.002*on" in fg.shot_jobs(c)["own"][0]["filters"]


def test_a_turned_shot_turns_what_lies_under_its_arc_and_leaves_the_rest():
    g = fg.shot_jobs(turned())
    assert [o["id"] for o in g["own"]] == ["b"] and [i["id"] for i in g["items"]] == ["a", "end"]
    f = g["own"][0]["filters"]
    assert f.count("scale=w=3840:h=2160") == 1                       # the picture is enlarged once, for turn and push
    assert f.index("rotate=") < f.index("maskedmerge") < f.index("zoompan=")       # turned first, then pushed
    # the part that turns: inside a circle 8 px smaller than the outline, blended in over 10 px (numbers of the
    # picture enlarged twice), about the centre of the circle
    mask = between(f, "geq=lum_expr='", "'")
    assert mask == "255*clip((4053.8-hypot(X-1917.3,Y-5144.1))/20,0,1)"
    assert f.endswith(",format=pix_fmts=yuv420p[vout]")


def test_the_turn_is_about_the_centre_of_the_circle_so_the_outline_stays_where_it_is():
    import math
    f = fg.shot_jobs(turned())["own"][0]["filters"]
    names = {"cos": math.cos, "sin": math.sin}
    px, py, cx, cy = 1917.3, 5144.1, 1919.5, 1079.5                 # centre of the circle, middle of the picture
    for n in (0, 12, 31):
        a = eval(between(f, "rotate=angle='", "'"), dict(names, n=n))
        tx = eval(between(f, "overlay=x='", "'"), dict(names, n=n))
        ty = eval(between(f, ":y='", "'"), dict(names, n=n))
        # `rotate` turns the picture clockwise about its middle; the overlay then moves it
        x = math.cos(a) * (px - cx) - math.sin(a) * (py - cy) + cx + tx
        y = math.sin(a) * (px - cx) + math.cos(a) * (py - cy) + cy + ty
        assert abs(x - px) < 0.01 and abs(y - py) < 0.01               # the centre of the circle does not move
    # the surface at the top of the arc goes 80 px a second to the right: 3.2 px a frame, 6.4 in the enlarged picture
    a0, a1 = (eval(between(f, "rotate=angle='", "'"), dict(names, n=n)) for n in (10, 11))
    assert (a1 - a0) * 2 * 2034.9 == pytest.approx(6.4, rel=1e-4)
    assert eval(between(f, "rotate=angle='", "'"), dict(names, n=0.4 * 31)) == pytest.approx(0)   # unturned at the lead


def test_a_turn_without_a_push_goes_back_to_the_size_of_the_film():
    c = turned(per_second=0)                                           # no turn needs no room
    del c["shots"][1]["push"]
    f = fg.shot_jobs(c)["own"][0]["filters"]
    assert "zoompan" not in f and f.index("maskedmerge") < f.index("scale=w=1920:h=1080")


def test_a_turned_picture_must_keep_its_edges_out_of_the_frame():
    c = turned()
    c["shots"][1]["push"] = {"per_second": 0.05}                       # starts at 1: the whole picture is shown
    with pytest.raises(ValueError, match="frame 0 .* \"from\" of 1.05"):
        fg.shot_jobs(c)
    # at frame 0 the copy is turned back and stands 39.6 px to the left; a start of 1.04 hides 36.9 px a side
    c["shots"][1]["push"] = {"per_second": 0.05, "from": 1.04}
    with pytest.raises(ValueError, match="1.05"):
        fg.shot_jobs(c)
    c["shots"][1]["push"] = {"per_second": 0.05, "from": 1.05}
    fg.shot_jobs(c)
    c["shots"][1]["push"] = {"per_second": 0, "from": 1.05}            # held at 1.05: 45.7 px hidden a side, and
    with pytest.raises(ValueError, match="frame 27 .* 1.07"):          # the copy is 46.7 px to the right by frame 27
        fg.shot_jobs(c)


def test_the_lower_edge_counts_too():
    c = turned()
    # a push about the lower edge keeps that edge in the film, and a turned picture is bare in its lower corners
    c["shots"][1]["push"] = {"per_second": 0.05, "from": 1.2, "y": 1.0}
    with pytest.raises(ValueError, match="No push about this point"):
        fg.shot_jobs(c)


def test_what_the_film_shows_of_the_turned_part_is_looked_at_frame_by_frame():
    shot, size = turned()["shots"][1], (1920, 1080)
    assert fg.bare(shot, size, 25, 0, 1.04) and not fg.bare(shot, size, 25, 0, 1.05)
    held = dict(shot, push={"per_second": 0})                          # no growth: only the start hides the edges
    assert fg.bare(held, size, 25, 31, 1.05)                           # 59.5 px to the right by the last frame
    assert not fg.bare(held, size, 25, 31, 1.07)                       # 62.8 px hidden a side
    still = dict(held, turn=dict(shot["turn"], per_second=0))
    assert not fg.bare(still, size, 25, 31, 1.0)                       # a picture that is not turned covers itself


def test_the_first_and_last_shot_of_a_loop_cannot_turn():
    c = turned(); c["loop"] = {"frames": 30}
    c["shots"][0]["turn"] = c["shots"][1]["turn"]
    with pytest.raises(ValueError, match="loop"):
        fg.shot_jobs(c)
