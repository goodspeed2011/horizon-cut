import io

import numpy as np

from frames import iter_raw_frames, scenes_to_cuts


def test_raw_bytes_become_frames_and_a_cut_off_tail_is_dropped():
    a = np.arange(2 * 3 * 3, dtype=np.uint8).reshape(2, 3, 3)
    b = a + 100
    stream = io.BytesIO(a.tobytes() + b.tobytes() + b"\x01\x02\x03")
    got = list(iter_raw_frames(stream, width=3, height=2))
    assert len(got) == 2
    assert np.array_equal(got[0], a) and np.array_equal(got[1], b)


def test_scene_times_become_frame_numbers():
    scenes = [{"start": 0, "end": 1.24}, {"start": 1.24, "end": 2.28}, {"start": 2.28, "end": 20.062}]
    assert scenes_to_cuts(scenes, fps=25.0) == [31, 57]


def test_every_stored_frame_comes_out_once_when_the_sound_starts_before_the_picture(tmp_path):
    import shutil
    import subprocess

    import pytest

    from frames import iter_frames
    if not shutil.which("ffmpeg"):
        pytest.skip("needs ffmpeg")
    clip = tmp_path / "late-picture.mkv"              # five frames whose picture starts 0.1 s after the sound
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-itsoffset", "0.1",
                    "-f", "lavfi", "-i", "testsrc=duration=0.2:rate=25:size=64x36",
                    "-f", "lavfi", "-i", "sine=duration=0.4", "-c:v", "ffv1", "-c:a", "pcm_s16le", str(clip)],
                   check=True)
    assert len(list(iter_frames(clip))) == 5
