"""tools/hear.py: the tones of a piece, half beat by half beat, and its key."""
import numpy as np

import hear

RATE = 22050


def notes(freqs, period, rate=RATE):
    """One sine tone per half beat, with its first two overtones."""
    n = int(period / 2 * rate)
    t = np.arange(n) / rate
    return np.concatenate([sum(0.3 / k * np.sin(2 * np.pi * k * f * t) for k in (1, 2, 3)) for f in freqs])


def test_each_half_beat_is_named_by_its_tone():
    a4, c5, e5 = 440.0, 523.25, 659.26
    line, _ = hear.tones(notes([a4, c5, e5, a4], 0.6), RATE, 0.6, 0.0, 0, 2)
    assert line == ["A", "C", "E", "A"]


def test_a_quiet_half_beat_is_a_dot():
    mono = np.concatenate([notes([440.0], 0.6), np.zeros(int(0.3 * RATE))])
    line, _ = hear.tones(mono, RATE, 0.6, 0.0, 0, 1)
    assert line == ["A", "."]


def test_the_notes_of_a_major_scale_fit_its_key():
    scale = [261.63, 293.66, 329.63, 349.23, 392.0, 440.0, 493.88, 523.25, 261.63, 392.0, 329.63, 261.63]
    _, total = hear.tones(notes(scale, 0.5), RATE, 0.5, 0.0, 0, len(scale) // 2)
    fit, name = hear.key(total)
    assert name == "C major" and fit > 0.6
