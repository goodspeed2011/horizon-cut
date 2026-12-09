"""tools/sound_profile.py: a soundtrack in numbers."""
import numpy as np
import pytest

import sound_profile as sp

SR = sp.SR


def clicks(moments, seconds, rate=SR):
    """Short bursts at the named moments over a quiet hum."""
    n = int(seconds * rate)
    t = np.arange(n) / rate
    out = 0.01 * np.sin(2 * np.pi * 110 * t)
    burst = np.random.default_rng(1).standard_normal(int(0.03 * rate)) * np.linspace(1, 0, int(0.03 * rate)) ** 2
    for m in moments:
        a = int(m * rate)
        out[a:a + len(burst)] += 0.5 * burst[:max(0, n - a)]
    return out


def test_cuts_are_read_from_frames_or_from_start_frames():
    assert sp.cuts_of({"fps": 25, "shots": [{"frames": 25}, {"frames": 50}, {"frames": 10}]}) == [1.0, 3.0]
    assert sp.cuts_of({"shots": [{"start_frame": 0}, {"start_frame": 50}]}) == [2.0]


def test_strokes_on_a_steady_pulse_are_counted_and_the_pulse_is_found():
    beats = [0.25 + 0.5 * k for k in range(16)]
    m = sp.measure(clicks(beats, 8.2), SR, cuts=[1.75, 3.25, 4.0])
    assert len(m["strokes"]) == 16
    for want, got in zip(beats, m["strokes"]):
        assert got == pytest.approx(want, abs=0.01)
    beats_per_pulse = m["pulse_seconds"] / 0.5                     # the beat or a whole number of beats
    assert beats_per_pulse == pytest.approx(round(beats_per_pulse), abs=0.06) and round(beats_per_pulse) >= 1
    assert m["pulse_strength"] > 0.5
    assert m["cuts"] == 3 and m["cuts_with_stroke"] == 2           # 4.0 s falls between two strokes


def test_a_low_tone_puts_its_energy_in_the_low_bands_and_is_heard_as_held():
    t = np.arange(4 * SR) / SR
    m = sp.measure(0.3 * np.sin(2 * np.pi * 100 * t), SR)
    assert m["bands_pct"]["60-120"] > 95
    assert any(abs(f - 100) < 15 for f in m["held_tones_hz"])
    assert m["thirds_db"][0] == pytest.approx(m["thirds_db"][2], abs=0.5)


def test_a_cut_list_belongs_to_the_file_before_it():
    assert sp.pairs(["a.wav", "a.json", "b.mp4"]) == [("a.wav", "a.json"), ("b.mp4", None)]
    with pytest.raises(SystemExit):
        sp.pairs(["a.json"])
