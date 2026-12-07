import numpy as np

from cuts import find_cuts, frame_steps, shot_ranges, shot_motion


def clip(*shots):
    """Frames for a list of (length, grey level, per-frame drift) shots, 8 x 12 pixels."""
    out = []
    for n, level, drift in shots:
        for i in range(n):
            out.append(np.full((8, 12, 3), level + i * drift, np.float32))
    return np.clip(np.stack(out), 0, 255).astype(np.uint8)


def test_steps_are_the_mean_change_between_neighbouring_frames():
    frames = clip((2, 10, 0), (1, 50, 0))
    assert frame_steps(frames).tolist() == [0.0, 40.0]


def test_a_hard_cut_is_reported_at_the_first_frame_of_the_new_shot():
    frames = clip((5, 20, 0), (4, 200, 0), (6, 90, 0))
    assert find_cuts(frame_steps(frames)) == [5, 9]


def test_a_shot_that_changes_every_frame_is_not_split():
    frames = clip((6, 20, 0), (8, 120, 9), (6, 30, 0))     # the middle shot moves 9 levels per frame
    assert find_cuts(frame_steps(frames)) == [6, 14]


def test_shot_ranges_cover_the_whole_clip():
    assert shot_ranges([5, 9], 15) == [(0, 5), (5, 9), (9, 15)]


def test_motion_inside_a_shot_ignores_the_cuts_at_its_ends():
    frames = clip((5, 20, 0), (4, 100, 3), (6, 90, 0))
    steps = frame_steps(frames)
    assert shot_motion(steps, 0, 5) == 0.0
    assert shot_motion(steps, 5, 9) == 3.0
    assert shot_motion(steps, 9, 15) == 0.0


def test_a_one_frame_shot_has_no_motion():
    assert shot_motion(np.array([50.0, 60.0]), 1, 2) == 0.0


def test_local_steps_see_a_small_moving_patch_that_the_whole_frame_average_hides():
    from cuts import local_steps
    frames = np.full((3, 64, 96, 3), 30, np.uint8)
    frames[1, 8:16, 8:16] = 110                      # an 8 x 8 patch flickers, 1% of the frame
    whole = frame_steps(frames)
    local = local_steps(frames, block=8)
    assert whole.max() < 1.0
    assert local.tolist() == [80.0, 80.0]
