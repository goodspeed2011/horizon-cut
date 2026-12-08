import numpy as np
import pytest

import beat as bt
import pulse as pl

RATE = bt.RATE


def piece(period, first, seconds, low_every=4, low_from=0, weak_between=0.0, rate=RATE):
    """A piece with a bright stroke on every beat, a weaker one between the beats if asked, and from beat
    `low_from` on a low stroke (a 60 Hz thump) on every beat, hard on the first of every `low_every`."""
    n = int(seconds * rate)
    out = 0.002 * np.random.default_rng(2).standard_normal(n)
    burst = np.random.default_rng(1).standard_normal(int(0.03 * rate)) * np.linspace(1, 0, int(0.03 * rate)) ** 2
    t = np.arange(int(0.25 * rate)) / rate
    thump = 3 * np.sin(2 * np.pi * 60 * t) * np.exp(-t / 0.08)

    def add(sound, moment, gain=1.0):
        a = int(round(moment * rate))
        if 0 <= a < n:
            out[a:a + len(sound)] += gain * sound[:n - a]

    k = 0
    while first + k * period < seconds:
        add(burst, first + k * period)
        if weak_between:
            add(burst, first + (k + 0.5) * period, weak_between)
        if k >= low_from:
            add(thump, first + k * period, 1.0 if (k - low_from) % low_every == 0 else 0.25)
        k += 1
    return out


def read(sound):
    return bt.rises(sound)


def test_the_tempo_and_the_first_beat_of_a_piece_are_found():
    period, first, share = pl.tempo(*read(piece(0.6383, 0.25, 28.0)), near=94)
    assert period == pytest.approx(0.6383, abs=0.0003)
    assert first == pytest.approx(0.25, abs=0.012)
    assert share > 0.9


def test_the_beats_are_the_strong_strokes_not_the_weak_ones_between_them():
    period, first, _ = pl.tempo(*read(piece(0.62, 0.4, 28.0, weak_between=0.4)), near=94)
    assert period == pytest.approx(0.62, abs=0.0003)
    assert first == pytest.approx(0.4, abs=0.012)


def test_the_first_beat_is_the_earliest_one_in_the_piece():
    _, first, _ = pl.tempo(*read(piece(0.64, 1.5, 28.0)), near=94)
    assert first == pytest.approx(1.5 - 2 * 0.64, abs=0.012)          # beats are counted back to the start


def test_a_steady_piece_has_its_strokes_on_the_line():
    times, curve = read(piece(0.6383, 0.25, 28.0))
    period, first, _ = pl.tempo(times, curve, near=94)
    off = pl.off_the_line(bt.strokes(times, curve), period, first)
    assert len(off) > 35 and np.abs(off).max() < 0.004


def test_tuning_brings_the_beat_of_the_piece_to_that_of_the_film():
    assert pl.tune(0.64, 0.64) == 0
    assert pl.tune(0.6383, 0.64) == pytest.approx(-0.046, abs=0.001)   # a little fast: tuned down, it runs slower
    assert 0.6383 / 2 ** (pl.tune(0.6383, 0.64) / 12) == pytest.approx(0.64)


def test_each_beat_is_read_low_and_high_and_the_bars_begin_on_the_low_strokes():
    sound = piece(0.64, 0.3, 28.0, low_every=4, low_from=9)
    period, first, _ = pl.tempo(*read(sound), near=94)
    rows = pl.table(sound, RATE, period, first)
    assert len(rows) == int((28.0 - first) / period)
    assert rows[9]["low"] - rows[5]["low"] > 20                        # the low sound comes in on beat 9
    assert rows[9]["low_stroke"] > rows[10]["low_stroke"] + 10
    assert pl.bar([r["low_stroke"] for r in rows]) == 1                # beats 9, 13, 17 ... : one past a multiple of 4
    assert pl.entry(rows) == 9


def test_a_piece_with_no_low_sound_has_no_entry():
    sound = piece(0.64, 0.3, 12.0, low_every=4, low_from=1000)
    period, first, _ = pl.tempo(*read(sound), near=94)
    assert pl.entry(pl.table(sound, RATE, period, first)) is None
