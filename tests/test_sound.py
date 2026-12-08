import numpy as np
import pytest

import sound as sd

RATE = 48000


def pluck(freq, seconds=0.5, amp=0.8):
    t = np.arange(int(seconds * RATE)) / RATE
    return (amp * np.sin(2 * np.pi * freq * t) * np.exp(-t * 8)).astype(np.float32)


def recording(freqs, gap=1.0, lead=0.3):
    out = np.zeros(int((lead + gap * len(freqs)) * RATE), np.float32)
    for k, f in enumerate(freqs):
        n = pluck(f)
        at = int((lead + k * gap) * RATE)
        out[at:at + len(n)] += n
    return out


def test_every_stroke_of_a_recording_is_found_where_it_starts():
    found = sd.onsets(recording([220, 330, 440]), RATE)
    assert len(found) == 3
    for k, s in enumerate(found):
        assert s / RATE == pytest.approx(0.3 + k, abs=0.02)


def test_a_quiet_recording_has_no_strokes():
    assert sd.onsets(np.zeros(RATE, np.float32), RATE) == []


def test_notes_run_from_one_stroke_to_the_next_and_end_in_silence():
    rec = recording([220, 330])
    notes = sd.slice_notes(rec, RATE, sd.onsets(rec, RATE), max_len=0.8)
    assert len(notes) == 2
    assert all(len(n) <= int(0.8 * RATE) for n in notes)
    assert all(abs(float(n[-1])) < 1e-4 for n in notes)
    assert all(float(np.abs(n).max()) > 0.5 for n in notes)


def test_the_pitch_of_a_note_is_read_in_hertz():
    assert sd.pitch(pluck(220), RATE) == pytest.approx(220, rel=0.02)
    assert sd.pitch(pluck(392), RATE) == pytest.approx(392, rel=0.02)


def test_cut_times_are_the_first_frames_of_the_shots():
    cut = {"fps": 25, "shots": [{"frames": 25}, {"frames": 10}, {"frames": 15}]}
    assert sd.cut_frames(cut) == [0, 25, 35]
    assert sd.frame_time(cut, 35) == pytest.approx(1.4)


def test_a_note_is_laid_exactly_on_its_time_and_notes_add_up():
    mix = np.zeros((RATE * 2, 2), np.float32)
    note = np.ones(100, np.float32)
    sd.lay(mix, note, 0.5, RATE, gain=0.5)
    sd.lay(mix, note, 0.5, RATE, gain=0.25)
    assert mix[int(0.5 * RATE) - 1].max() == 0
    assert mix[int(0.5 * RATE), 0] == pytest.approx(0.75) and mix[int(0.5 * RATE) + 99, 1] == pytest.approx(0.75)
    assert mix[int(0.5 * RATE) + 100].max() == 0


def test_a_note_that_runs_past_the_end_is_cut_off_there():
    mix = np.zeros((1000, 2), np.float32)
    sd.lay(mix, np.ones(500, np.float32), 900 / RATE, RATE)
    assert mix[999, 0] == 1 and len(mix) == 1000


def test_panning_moves_a_note_between_the_two_sides():
    mix = np.zeros((1000, 2), np.float32)
    sd.lay(mix, np.ones(10, np.float32), 0, RATE, pan=-1)
    assert mix[0, 0] > 0.9 and mix[0, 1] == pytest.approx(0, abs=1e-6)


def test_loudness_grows_evenly_from_the_first_step_to_the_last():
    g = sd.ramp(5, 0.2, 1.0)
    assert g[0] == pytest.approx(0.2) and g[-1] == pytest.approx(1.0)
    assert np.allclose(np.diff(g), np.diff(g)[0])
    assert sd.ramp(1, 0.2, 1.0) == [1.0]


def test_the_mix_is_brought_to_a_peak_without_changing_its_shape():
    mix = np.array([[0.1, -0.2], [0.4, 0.05]], np.float32)
    out = sd.to_peak(mix, -6.0)
    assert np.abs(out).max() == pytest.approx(10 ** (-6 / 20), rel=1e-4)
    assert out[0, 0] / out[1, 0] == pytest.approx(0.25)


def test_notes_can_be_put_in_order_of_pitch():
    notes = [pluck(440), pluck(220), pluck(330)]
    ordered = sd.by_pitch(notes, RATE)
    assert [round(sd.pitch(n, RATE) / 10) for n in ordered] == [22, 33, 44]


def test_the_sound_file_is_never_written_over_an_existing_one(tmp_path):
    out = tmp_path / "s.wav"; out.write_bytes(b"x")
    with pytest.raises(SystemExit):
        sd.main(["cut.json", "score.json", "--raw", str(tmp_path), "--out", str(out)])


def test_a_ringing_note_that_wavers_is_still_one_stroke():
    t = np.arange(int(1.5 * RATE)) / RATE
    note = (0.8 * np.sin(2 * np.pi * 220 * t) * np.exp(-t * 1.5) * (1 + 0.35 * np.sin(2 * np.pi * 6 * t))).astype(np.float32)
    rec = np.concatenate([np.zeros(int(0.2 * RATE), np.float32), note, note])
    found = sd.onsets(rec, RATE)
    assert len(found) == 2
    assert found[1] / RATE == pytest.approx(1.7, abs=0.01)


def test_a_stroke_at_the_very_start_of_a_recording_is_found():
    assert [round(s / RATE, 2) for s in sd.onsets(recording([220, 330], lead=0.0), RATE)] == [0.0, 1.0]


def test_a_soft_stroke_over_a_ringing_one_is_found():
    rec = recording([110], gap=2.0)
    soft = pluck(660, amp=0.2)
    at = int(0.6 * RATE)
    rec[at:at + len(soft)] += soft
    assert [round(s / RATE, 2) for s in sd.onsets(rec, RATE)] == [0.3, 0.6]


def test_a_note_can_be_tuned_up_or_down_by_semitones():
    up = sd.retune(pluck(220, seconds=1.0), 12)
    assert sd.pitch(up, RATE) == pytest.approx(440, rel=0.02)
    assert len(up) == pytest.approx(RATE / 2, abs=2)
    same = pluck(220)
    assert np.array_equal(sd.retune(same, 0), same)


def test_notes_of_different_levels_are_brought_to_the_same_peak():
    out = sd.even_out([pluck(220, amp=0.9), pluck(330, amp=0.1)])
    assert [float(np.abs(n).max()) for n in out] == pytest.approx([1.0, 1.0])


def test_the_room_lets_a_sound_ring_on_after_it_stops():
    dry = np.zeros((RATE * 2, 2), np.float32)
    dry[:2400] = 0.5
    wet = sd.room(dry, RATE, seconds=1.0, wet=0.3)
    assert wet.shape == dry.shape
    assert np.abs(wet[4800:24000]).max() > 1e-3                 # a tail where the dry sound is silent
    assert np.abs(wet[4800:9600]).mean() > np.abs(wet[40000:44800]).mean() * 3      # and it dies away
    assert np.array_equal(sd.room(dry, RATE, seconds=1.0, wet=0.0), dry)
    assert np.array_equal(sd.room(dry, RATE, seconds=1.0, wet=0.3), wet)            # the same every time


def score_mix(layers, **more):
    cut = {"fps": 25, "shots": [{"frames": 25}, {"frames": 25}, {"frames": 50}]}
    rec = np.stack([recording([220, 330, 440])] * 2, axis=1)
    return sd.build(cut, {"rate": RATE, "room": {"wet": 0}, "layers": layers, **more}, lambda name: rec)


def test_a_cuts_layer_puts_one_note_on_the_first_frame_of_each_shot():
    mix = score_mix([{"kind": "cuts", "source": "x", "shots": [1, 2], "max_len": 0.4}])
    assert len(mix) == 4 * RATE
    assert np.abs(mix[:RATE - 10]).max() == 0                              # shot 0 is not in the range
    for second in (1, 2):
        assert np.abs(mix[second * RATE:second * RATE + 2400]).max() > 0.2
        assert np.abs(mix[second * RATE - 4800:second * RATE - 10]).max() < 0.01


def test_the_notes_of_a_cuts_layer_can_be_named_one_by_one():
    mix = score_mix([{"kind": "cuts", "source": "x", "shots": [0, 1], "notes": [2, 0], "max_len": 0.4}])
    assert sd.pitch(mix[:RATE // 2], RATE) == pytest.approx(440, rel=0.02)
    assert sd.pitch(mix[RATE:RATE + RATE // 2], RATE) == pytest.approx(220, rel=0.02)


def test_a_span_layer_lays_a_stretch_of_the_recording_on_a_frame():
    mix = score_mix([{"kind": "span", "source": "x", "start": 1.3, "length": 0.5, "frames": [50], "gain": [1.0]}])
    assert np.abs(mix[:2 * RATE - 10]).max() == 0
    assert sd.pitch(mix[2 * RATE:2 * RATE + RATE // 2], RATE) == pytest.approx(330, rel=0.02)


def test_a_layer_can_be_tuned():
    mix = score_mix([{"kind": "span", "source": "x", "start": 0.3, "length": 0.6, "frames": [0], "gain": [1.0], "tune": 12}])
    assert sd.pitch(mix[:RATE // 4], RATE) == pytest.approx(440, rel=0.02)


def test_the_mix_can_fade_to_silence_at_its_end():
    cut = {"fps": 25, "shots": [{"frames": 100}]}
    tone = np.stack([np.sin(2 * np.pi * 220 * np.arange(5 * RATE) / RATE).astype(np.float32)] * 2, axis=1)
    layers = [{"kind": "span", "source": "x", "start": 0, "length": 5.0, "frames": [0], "gain": [1.0], "fade": [0, 0]}]
    plain = sd.build(cut, {"rate": RATE, "room": {"wet": 0}, "layers": layers}, lambda name: tone)
    faded = sd.build(cut, {"rate": RATE, "room": {"wet": 0}, "layers": layers, "fade_out": 0.5}, lambda name: tone)
    assert np.abs(plain[-2400:]).max() > 0.5
    assert np.abs(faded[-48:]).max() < 1e-2
    assert np.abs(faded[int(3.2 * RATE):int(3.4 * RATE)]).max() > 0.5


def band_share(x, lo, hi):
    spec = np.abs(np.fft.rfft(x)) ** 2
    freq = np.fft.rfftfreq(len(x), 1 / RATE)
    return float(spec[(freq >= lo) & (freq < hi)].sum() / spec.sum())


def test_brightening_raises_the_top_and_leaves_the_bottom_alone():
    t = np.arange(RATE) / RATE
    low, high = np.sin(2 * np.pi * 200 * t), np.sin(2 * np.pi * 6000 * t)
    out = sd.shelf((low + high).astype(np.float32), RATE, 12.0)
    spec = np.abs(np.fft.rfft(out)) / (RATE / 2)
    assert spec[200] == pytest.approx(1.0, abs=0.02)
    assert 20 * np.log10(spec[6000]) == pytest.approx(12.0, abs=0.2)
    lower = np.abs(np.fft.rfft(sd.shelf((low + high).astype(np.float32), RATE, 12.0, corner=100.0))) / (RATE / 2)
    assert 20 * np.log10(lower[200]) == pytest.approx(12.0, abs=0.2)      # from 100 Hz up, 200 Hz is raised too


def test_a_held_tone_has_its_pitch_and_follows_its_level_points():
    out = sd.tone(2 * RATE, RATE, [50.0], [[0, -40], [1, -20], [2, -20]])
    assert out.shape == (2 * RATE, 2)
    assert band_share(out[:, 0], 45, 55) > 0.99
    start, end = np.abs(out[:RATE // 10, 0]).max(), np.abs(out[RATE:, 0]).max()
    assert 20 * np.log10(end) == pytest.approx(-20.0, abs=0.2)
    assert end > 5 * start


def test_a_held_tone_sways_when_its_two_sides_differ():
    out = sd.tone(RATE, RATE, [50.0], [[0, 0]], beat=1.0)       # 51 Hz on the right: whole turns in a second
    assert not np.allclose(out[:, 0], out[:, 1])
    assert band_share(out[:, 1], 45, 55) > 0.99


def test_a_rush_grows_and_stays_inside_its_band():
    out = sd.rush(RATE, RATE, [1000, 4000])
    assert out.shape == (RATE, 2)
    quarter = RATE // 4
    assert np.abs(out[3 * quarter:, 0]).mean() > 10 * np.abs(out[:quarter, 0]).mean()
    assert band_share(out[:, 0], 800, 4500) > 0.95
    assert abs(float(out[-1, 0])) < 1e-3


def test_layers_made_in_code_need_no_recording():
    cut = {"fps": 25, "shots": [{"frames": 25}, {"frames": 25}]}
    score = {"rate": RATE, "room": {"wet": 0}, "peak_db": -1.0, "layers": [
        {"kind": "tone", "hz": [60.0], "points": [[0, -20], [2, -20]]},
        {"kind": "rush", "to_frame": 25, "length": 0.5, "band": [1000, 4000], "gain": 1.0}]}
    mix = sd.build(cut, score, lambda name: (_ for _ in ()).throw(AssertionError("no recording is read")))
    assert len(mix) == 2 * RATE
    before, after = mix[int(0.9 * RATE):RATE, 0], mix[int(1.05 * RATE):int(1.15 * RATE), 0]
    assert band_share(before, 800, 4500) > 0.5          # the rush is there just before the frame
    assert band_share(after, 800, 4500) < 0.01          # and gone after it: only the tone is left


def test_a_layer_can_be_brightened():
    rec = np.stack([recording([220])] * 2, axis=1)
    rec += (0.01 * np.sin(2 * np.pi * 6000 * np.arange(len(rec)) / RATE))[:, None].astype(np.float32)
    cut = {"fps": 25, "shots": [{"frames": 50}]}
    plain = {"rate": RATE, "room": {"wet": 0}, "layers": [{"kind": "span", "source": "a", "start": 0.0, "length": 1.5, "frames": [0]}]}
    bright = {"rate": RATE, "room": {"wet": 0}, "layers": [dict(plain["layers"][0], bright=12)]}
    a = sd.build(cut, plain, lambda name: rec.copy())
    b = sd.build(cut, bright, lambda name: rec.copy())
    assert band_share(b[:, 0], 5000, 7000) > 5 * band_share(a[:, 0], 5000, 7000)


def test_a_layer_can_name_its_places_in_beats():
    beat = {"frames": 14, "first": 2}
    assert sd.places(beat, {"beats": [0, 1, 2.5]}) == [2, 16, 37]
    assert sd.places(beat, {"frames": [5, 9]}) == [5, 9]
    assert sd.places(None, {"frames": [5, 9]}) == [5, 9]
    with pytest.raises(SystemExit, match="beat"):
        sd.places(None, {"beats": [0]})


def test_a_stroke_on_a_beat_sounds_exactly_there():
    rec = np.stack([recording([220])] * 2, axis=1)
    cut = {"fps": 25, "beat": {"frames": 14, "first": 0}, "shots": [{"frames": 100}]}
    score = {"rate": RATE, "room": {"wet": 0}, "layers": [
        {"kind": "span", "source": "a", "start": 0.3, "length": 0.4, "beats": [1, 2.5], "fade": [0, 0.05]}]}
    mix = sd.build(cut, score, lambda name: rec.copy())
    loud = np.flatnonzero(np.abs(mix[:, 0]) > 0.02)
    first = int(round(14 / 25 * RATE))                       # beat 1 is frame 14
    assert abs(int(loud[0]) - first) < RATE * 0.004
    second = int(round(35 / 25 * RATE))                      # beat 2.5 is frame 35
    after = loud[loud > first + int(0.45 * RATE)]
    assert abs(int(after[0]) - second) < RATE * 0.004


def test_the_drum_machine_voices_sit_where_they_should():
    assert band_share(sd.drum("kick", RATE)[:, 0], 0, 160) > 0.9
    assert band_share(sd.drum("hat", RATE)[:, 0], 6500, 17000) > 0.95
    assert band_share(sd.drum("clap", RATE)[:, 0], 800, 6500) > 0.95
    assert band_share(sd.drum("snare", RATE)[:, 0], 150, 11000) > 0.95
    assert len(sd.drum("open_hat", RATE)) > 3 * len(sd.drum("hat", RATE))
    for voice in ("kick", "hat", "open_hat", "clap", "snare"):
        assert abs(float(np.abs(sd.drum(voice, RATE)).max()) - 1.0) < 1e-6
    with pytest.raises(SystemExit, match="cowbell"):
        sd.drum("cowbell", RATE)


def test_a_bass_note_has_overtones_for_small_loudspeakers():
    note = sd.bass(RATE, 82.4, 1.0)[:, 0]
    assert len(note) == RATE
    assert band_share(note, 60, 110) > 0.5
    assert band_share(note, 200, 700) > 0.05                 # the third, fifth and seventh partials


def test_gain_is_one_number_for_all_strokes_or_one_each():
    assert sd.gains({"gain": 0.5}, 3) == [0.5, 0.5, 0.5]
    assert sd.gains({"gain": [0.1, 0.2]}, 2) == [0.1, 0.2]
    assert sd.gains({}, 2) == [1.0, 1.0]


def test_drum_and_bass_layers_land_on_their_beats_and_a_dry_layer_skips_the_room():
    cut = {"fps": 25, "beat": {"frames": 16, "first": 0}, "shots": [{"frames": 100}]}
    layers = [{"kind": "drum", "voice": "hat", "beats": [1, 2.5], "gain": 0.5, "dry": True},
              {"kind": "bass", "beats": [3], "hz": [82.4], "lengths": [1.0], "gain": 0.5, "dry": True}]
    mix = sd.build(cut, {"rate": RATE, "room": {"seconds": 1.5, "wet": 0.5}, "peak_db": -1.0, "layers": layers}, None)
    loud = np.flatnonzero(np.abs(mix[:, 0]) > 0.05)
    assert abs(int(loud[0]) - int(16 / 25 * RATE)) < RATE * 0.003          # the hat on beat 1
    quiet = mix[int(0.9 * RATE):int(1.5 * RATE), 0]                        # between the two hats: no ring of a room
    assert float(np.abs(quiet).max()) < 1e-4
    low = mix[int(48 / 25 * RATE):int(64 / 25 * RATE), 0]                  # the bass note, beat 3 to beat 4
    assert band_share(low, 60, 110) > 0.5
    wet = sd.build(cut, {"rate": RATE, "room": {"seconds": 1.5, "wet": 0.5}, "peak_db": -1.0,
                         "layers": [dict(layers[0], dry=False)]}, None)
    assert float(np.abs(wet[int(0.9 * RATE):int(1.5 * RATE), 0]).max()) > 1e-4



def how_high(x, rate=RATE):
    """The pitch of a clean tone at every moment, in hertz (from the turning of its phase)."""
    spec = np.fft.fft(x)
    half = np.zeros(len(x)); half[0] = 1; half[1:(len(x) + 1) // 2] = 2
    phase = np.unwrap(np.angle(np.fft.ifft(spec * half)))
    hz = np.diff(phase) * rate / (2 * np.pi)
    return np.convolve(hz, np.ones(480) / 480, "same")                 # over a hundredth of a second


def held(freq=440.0, seconds=1.5):
    t = np.arange(int(seconds * RATE)) / RATE
    return np.stack([0.5 * np.sin(2 * np.pi * freq * t)] * 2, axis=1).astype(np.float32)


def test_a_note_can_break_and_fall_the_way_a_pressed_string_is_let_go():
    out = sd.bent(held(), RATE, {"fall": 1, "hold": 0.1, "over": 0.1})
    hz = how_high(out[:, 0])
    assert hz[int(0.05 * RATE)] == pytest.approx(440, abs=1)            # as it was while it is held
    assert hz[int(0.5 * RATE)] == pytest.approx(440 / 2 ** (1 / 12), abs=1)   # a semitone lower after the fall
    assert 440 / 2 ** (1 / 12) < hz[int(0.15 * RATE)] < 440            # on its way in between
    assert len(out) > len(held())                                       # lower is slower: the note lasts longer


def test_a_note_can_start_above_its_pitch_and_come_down_to_it():
    out = sd.bent(held(), RATE, {"from": 1, "hold": 0.1, "over": 0.1})
    hz = how_high(out[:, 0])
    assert hz[int(0.05 * RATE)] == pytest.approx(440 * 2 ** (1 / 12), abs=1)   # a semitone above while it is held
    assert hz[int(0.5 * RATE)] == pytest.approx(440, abs=1)                    # then the note of the recording


def test_a_note_can_shake_upward_from_its_pitch_and_back():
    out = sd.bent(held(), RATE, {"shake": 1.0, "hz": 2.0, "after": 0.2, "grow": 0.0})
    hz = how_high(out[:, 0])
    assert hz[int(0.1 * RATE)] == pytest.approx(440, abs=1)             # still before the shake begins
    top = 440 * 2 ** (1 / 12)
    assert hz[int(0.45 * RATE)] == pytest.approx(top, abs=2)            # half a sway later: a semitone up
    assert hz[int(0.70 * RATE)] == pytest.approx(440, abs=2)            # a whole sway later: back
    assert hz[int(0.2 * RATE):int(1.2 * RATE)].min() > 438              # it never goes below the note


def test_a_shake_grows_in_and_a_note_left_alone_is_unchanged():
    out = sd.bent(held(), RATE, {"shake": 1.0, "hz": 5.0, "after": 0.1, "grow": 0.6})
    hz = how_high(out[:, 0])
    early = hz[int(0.1 * RATE):int(0.3 * RATE)].max() - 440
    late = hz[int(0.8 * RATE):int(1.0 * RATE)].max() - 440
    assert 0 < early < 0.5 * late and late == pytest.approx(440 * (2 ** (1 / 12) - 1), abs=2)
    assert np.array_equal(sd.bent(held(), RATE, None), held())
    assert np.array_equal(sd.bent(held(), RATE, {}), held())


def test_a_layer_can_bend_its_notes_one_by_one_and_they_still_start_on_their_frames():
    cut = {"fps": 25, "beat": {"frames": 10}, "shots": [{"frames": 100}]}
    layer = {"kind": "at", "source": "a.wav", "beats": [1, 4], "notes": [0, 0], "max_len": 0.9}
    read = lambda name: np.stack([recording([440])] * 2, axis=1)
    plain = sd.build(cut, {"layers": [layer], "room": {"wet": 0}}, read)
    bends = dict(layer, bends=[None, {"fall": 2, "hold": 0.05, "over": 0.05}])
    bent = sd.build(cut, {"layers": [bends], "room": {"wet": 0}}, read)
    first, second = slice(int(0.4 * RATE), int(0.8 * RATE)), slice(int(1.6 * RATE), int(2.0 * RATE))
    assert np.allclose(plain[first], bent[first], atol=1e-4)             # the first note is left as it is
    assert sd.pitch(plain[second.start + int(0.12 * RATE):second.stop], RATE) == pytest.approx(440, rel=0.01)
    assert sd.pitch(bent[second.start + int(0.12 * RATE):second.stop], RATE) == pytest.approx(440 / 2 ** (2 / 12), rel=0.01)
    for mix in (plain, bent):                                            # and both begin on beat 4 = frame 40
        loud = np.flatnonzero(np.abs(mix[int(1.5 * RATE):, 0]) > 0.05 * np.abs(mix).max())[0]
        assert (int(1.5 * RATE) + loud) / RATE == pytest.approx(1.6, abs=0.01)
