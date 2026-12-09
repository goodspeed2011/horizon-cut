"""tools/blind_listen.py: one question for every piece; nothing goes to the network here."""
import json

import pytest

import blind_listen as bl


@pytest.fixture
def fake(monkeypatch):
    calls = []

    def run(endpoint, payload, units, label, batch):
        calls.append({"endpoint": endpoint, "payload": payload, "units": units, "label": label, "batch": batch})
        if label == "listen:broken":
            raise RuntimeError("the call failed")
        return {"output": f"answer for {label}"}

    monkeypatch.setattr(bl.fal_client, "run", run)
    monkeypatch.setattr(bl.fal_client, "batch_spent", lambda batch: 0.01 * len(calls))
    monkeypatch.setattr(bl, "seconds_of", lambda path: 11.0)
    return calls


def test_every_piece_gets_the_same_question_and_is_priced_by_the_five_seconds(tmp_path, fake):
    a, b = tmp_path / "a.mp3", tmp_path / "b.wav"
    a.write_bytes(b"ID3fake"); b.write_bytes(b"RIFFfake")
    out = tmp_path / "answers.json"
    bl.main([str(out), f"qx1={a}", f"qx2={b}", "--batch", "L-test"])
    assert [c["label"] for c in fake] == ["listen:qx1", "listen:qx2"]
    assert all(c["endpoint"] == bl.ENDPOINT and c["batch"] == "L-test" and c["units"] == 3 for c in fake)
    assert fake[0]["payload"]["prompt"] == fake[1]["payload"]["prompt"] == bl.PROMPT
    assert fake[0]["payload"]["audio_url"].startswith("data:audio/mpeg;base64,")
    assert fake[1]["payload"]["audio_url"].startswith("data:audio/wav;base64,")
    assert "qx1" not in json.dumps(fake[0]["payload"])
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["answers"] == {"qx1": "answer for listen:qx1", "qx2": "answer for listen:qx2"}


def test_answers_already_paid_for_are_on_disk_when_a_later_call_fails(tmp_path, fake):
    a = tmp_path / "a.mp3"
    a.write_bytes(b"x")
    out = tmp_path / "answers.json"
    with pytest.raises(RuntimeError):
        bl.listen(out, [("one", a), ("broken", a)], "L-test")
    assert json.loads(out.read_text(encoding="utf-8"))["answers"] == {"one": "answer for listen:one"}


def test_an_existing_answers_file_is_not_written_over_and_nothing_is_sent(tmp_path, fake):
    out = tmp_path / "answers.json"
    out.write_text("{}")
    with pytest.raises(SystemExit):
        bl.listen(out, [("one", tmp_path / "a.mp3")], "L-test")
    assert fake == []


def test_units_round_up_to_the_next_five_seconds():
    assert bl.units_of(5.0) == 1 and bl.units_of(5.1) == 2 and bl.units_of(24.9) == 5
