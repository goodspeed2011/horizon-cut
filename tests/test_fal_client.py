import json

import pytest

import fal_client as fc


@pytest.fixture
def fal(tmp_path, monkeypatch):
    """A fal that answers from a script: each call to _http takes the next answer for its (method, url)."""
    calls, script = [], {}

    def http(method, url, payload=None, timeout=120):
        calls.append((method, url))
        answers = script[(method, url)]
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(fc, "_http", http)
    monkeypatch.setattr(fc, "COST_LOG", tmp_path / "cost_log.jsonl")
    monkeypatch.setattr(fc, "REQUESTS", tmp_path / "requests.local.jsonl", raising=False)
    monkeypatch.setattr(fc, "_PRICE_CACHE", {"some/model": (0.05, "seconds")})
    monkeypatch.setattr(fc.time, "sleep", lambda s: None)
    monkeypatch.setenv("FAL_BATCH_CAP_USD", "2")
    job = {"request_id": "r1", "status_url": "https://q/requests/r1/status", "response_url": "https://q/requests/r1"}
    script[("POST", "https://queue.fal.run/some/model")] = [job]
    script[("GET", "https://q/requests/r1")] = [{"video": {"url": "https://x/v.mp4"}}]
    return script, calls, tmp_path / "cost_log.jsonl"


def rows(path):
    return [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []


def test_a_poll_that_fails_on_the_network_is_tried_again(fal):
    script, calls, log = fal
    script[("GET", "https://q/requests/r1/status")] = [fc.NetworkError("timed out"), fc.NetworkError("timed out"),
                                                       {"status": "IN_PROGRESS"}, {"status": "COMPLETED"}]
    assert fc.run("some/model", {"prompt": "x"}, 4, "shot", "batch") == {"video": {"url": "https://x/v.mp4"}}
    assert calls.count(("GET", "https://q/requests/r1/status")) == 4


def test_polling_gives_up_when_the_network_stays_down(fal):
    script, calls, log = fal
    script[("GET", "https://q/requests/r1/status")] = [fc.NetworkError("down")]
    with pytest.raises(fc.NetworkError):
        fc.run("some/model", {"prompt": "x"}, 4, "shot", "batch")
    assert calls.count(("GET", "https://q/requests/r1/status")) == fc.POLL_RETRIES + 1


def test_the_cost_is_written_as_soon_as_the_request_is_accepted(fal):
    script, calls, log = fal
    script[("GET", "https://q/requests/r1/status")] = [fc.NetworkError("down")]
    with pytest.raises(fc.NetworkError):
        fc.run("some/model", {"prompt": "x"}, 4, "shot", "batch")
    (row,) = rows(log)
    assert row["usd"] == pytest.approx(0.2) and row["label"] == "shot" and row["batch"] == "batch"


def test_the_address_of_a_request_is_kept_beside_the_cost_log_and_not_in_it(fal):
    script, calls, log = fal
    script[("GET", "https://q/requests/r1/status")] = [fc.NetworkError("down")]
    with pytest.raises(fc.NetworkError):
        fc.run("some/model", {"prompt": "x"}, 4, "shot", "batch")
    assert "request" not in rows(log)[0] and "https://" not in log.read_text()
    (kept,) = rows(log.with_name("requests.local.jsonl"))
    assert (kept["request"], kept["label"], kept["batch"]) == ("https://q/requests/r1", "shot", "batch")


def test_a_request_that_is_refused_costs_nothing(fal):
    script, calls, log = fal
    script[("POST", "https://queue.fal.run/some/model")] = [fc.FalError("HTTP 422")]
    with pytest.raises(fc.FalError):
        fc.run("some/model", {"prompt": "x"}, 4, "shot", "batch")
    assert rows(log) == []


def test_an_answer_other_than_waiting_or_done_stops_the_wait(fal):
    script, calls, log = fal
    script[("GET", "https://q/requests/r1/status")] = [{"status": "FAILED"}]
    with pytest.raises(fc.FalError, match="FAILED"):
        fc.run("some/model", {"prompt": "x"}, 4, "shot", "batch")


def test_a_request_can_be_collected_later_by_its_address(fal):
    script, calls, log = fal
    script[("GET", "https://q/requests/r1/status")] = [{"status": "IN_PROGRESS"}, {"status": "COMPLETED"}]
    assert fc.collect("https://q/requests/r1") == {"video": {"url": "https://x/v.mp4"}}
    assert rows(log) == []                                  # collecting does not write a cost; the caller does


def test_a_cost_can_be_written_for_a_request_that_was_lost(fal):
    script, calls, log = fal
    fc.log_cost("some/model", 4, "shot", "batch", request="https://q/requests/r1")
    assert rows(log)[0]["usd"] == pytest.approx(0.2) and fc.batch_spent("batch") == pytest.approx(0.2)


def test_the_log_knows_which_requests_it_has_already_costed(fal):
    script, calls, log = fal
    assert not fc.logged("https://q/requests/r1")
    fc.log_cost("some/model", 4, "shot", "batch", request="https://q/requests/r1")
    assert fc.logged("https://q/requests/r1") and not fc.logged("https://q/requests/r2")
