"""Cost-guarded fal.ai wrapper (stdlib only).

Every call is priced before it runs, checked against a per-batch cap, and written to a cost log.
The API key is never logged or put in an exception.

Key lookup, in order:
  1. the FAL_KEY environment variable
  2. a FAL_KEY=... line in the file named by FAL_ENV_FILE
  3. a FAL_KEY=... line in ./.env in the repository root (git ignores that file; never commit a key)

Cap: FAL_BATCH_CAP_USD (default 2.0) per batch name. A call that would pass the cap raises BudgetError
before anything is sent.

A queued request is paid for once fal has accepted it, whether or not this program lives to see the result.
So the cost is written to the log as soon as the request is accepted, and a poll that fails on the network
is tried again. The address of the request goes into costs/requests.local.jsonl, a file that stays out of
git. If the wait is lost all the same, `collect(address)` fetches the result later without sending the
request a second time.
"""
import json, os, pathlib, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
COST_LOG = ROOT / "costs" / "cost_log.jsonl"
REQUESTS = ROOT / "costs" / "requests.local.jsonl"     # addresses of accepted requests; not in git
_PRICE_CACHE: dict = {}


class BudgetError(RuntimeError):
    pass


class FalError(RuntimeError):
    pass


class NetworkError(FalError):
    """The request did not get through or the answer did not come back; it says nothing about the job."""


POLL_RETRIES = 20          # polls in a row that may fail on the network before the wait is given up


def _env_files():
    named = os.environ.get("FAL_ENV_FILE")
    if named:
        yield pathlib.Path(named)
    yield ROOT / ".env"


def _load_key() -> str:
    k = os.environ.get("FAL_KEY")
    if k:
        return k
    for f in _env_files():
        if not f.is_file():
            continue
        for line in f.read_text().splitlines():
            line = line.strip()
            if line.startswith("FAL_KEY="):
                return line.split("=", 1)[1].strip().strip("'\"")
    raise FalError("FAL_KEY not found: set the FAL_KEY environment variable, or put a FAL_KEY=... line in a "
                   "file and name it with FAL_ENV_FILE, or in .env in the repository root")


def _scrub(s: str) -> str:
    try:
        k = _load_key()
    except Exception:
        return s
    return s.replace(k, "***") if k else s


def _http(method: str, url: str, payload=None, timeout: int = 120) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Key " + _load_key(), "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode()[:500]
        except Exception:
            pass
        raise FalError(_scrub(f"HTTP {e.code} for {url}: {body}")) from None
    except urllib.error.URLError as e:
        raise NetworkError(_scrub(f"network error for {url}: {e.reason}")) from None
    except OSError as e:                                     # a read that times out after the headers arrived
        raise NetworkError(_scrub(f"network error for {url}: {e}")) from None


def price(endpoint: str) -> tuple[float, str]:
    """(unit price in USD, unit name) from fal's pricing API."""
    if endpoint not in _PRICE_CACHE:
        q = urllib.parse.urlencode({"endpoint_id": endpoint})
        d = _http("GET", f"https://api.fal.ai/v1/models/pricing?{q}")
        rows = [p for p in d.get("prices", []) if p.get("endpoint_id") == endpoint]
        if not rows:
            raise FalError(f"no pricing for {endpoint}")
        _PRICE_CACHE[endpoint] = (float(rows[0]["unit_price"]), rows[0]["unit"])
    return _PRICE_CACHE[endpoint]


def _rows():
    if not COST_LOG.exists():
        return []
    return [json.loads(l) for l in COST_LOG.read_text().splitlines() if l.strip()]


def batch_spent(batch: str) -> float:
    return sum(r["usd"] for r in _rows() if r["batch"] == batch)


def _request_rows():
    if not REQUESTS.exists():
        return []
    return [json.loads(l) for l in REQUESTS.read_text().splitlines() if l.strip()]


def logged(request_url: str) -> bool:
    """Whether the cost of this request has already been written."""
    return any(r.get("request") == request_url for r in _request_rows())


def total_spent() -> float:
    return sum(r["usd"] for r in _rows())


def _poll(url: str) -> dict:
    """GET that is tried again while the network is down, up to POLL_RETRIES times in a row."""
    for attempt in range(POLL_RETRIES + 1):
        try:
            return _http("GET", url)
        except NetworkError:
            if attempt == POLL_RETRIES:
                raise
            time.sleep(min(30.0, 2.0 * (attempt + 1)))


def _wait(status_url: str, response_url: str, poll: float = 3.0, max_wait: int = 900) -> dict:
    t0 = time.time()
    while True:
        s = _poll(status_url)
        if s.get("status") == "COMPLETED":
            return _poll(response_url)
        if s.get("status") not in ("IN_QUEUE", "IN_PROGRESS"):
            raise FalError(f"unexpected status {s.get('status')}")
        if time.time() - t0 > max_wait:
            raise FalError("timeout waiting for job")
        time.sleep(poll)


def collect(request_url: str) -> dict:
    """The result of a request that was accepted earlier, by its address (its row in requests.local.jsonl)."""
    return _wait(request_url.rstrip("/") + "/status", request_url)


def log_cost(endpoint: str, units: float, label: str, batch: str, request: str | None = None) -> float:
    """Write one cost row (units x unit price) and return the amount."""
    p, _unit = price(endpoint)
    rec = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "endpoint": endpoint,
           "label": label, "batch": batch, "units": units, "usd": round(units * p, 6)}
    COST_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(COST_LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    if request:
        REQUESTS.parent.mkdir(parents=True, exist_ok=True)
        with open(REQUESTS, "a") as f:
            f.write(json.dumps({"ts": rec["ts"], "label": label, "batch": batch, "request": request}) + "\n")
    return rec["usd"]


def run(endpoint: str, payload: dict, units: float, label: str, batch: str, queue: bool = True) -> dict:
    """Run one call. units = the number priced by the endpoint's unit (images, audios, seconds, 1000 tokens...).

    The cost written to the log is units x unit price, an estimate made before the call. Where an endpoint bills
    by something the caller cannot know in advance, check fal's billing page afterwards and correct the log.
    """
    p, _unit = price(endpoint)
    est = units * p
    cap = float(os.environ.get("FAL_BATCH_CAP_USD", "2.0"))
    spent = batch_spent(batch)
    if spent + est > cap + 1e-9:
        raise BudgetError(f"batch {batch!r}: spent ${spent:.3f} + est ${est:.3f} exceeds cap ${cap:.2f}")
    if not queue:
        out = _http("POST", f"https://fal.run/{endpoint}", payload, timeout=600)
        log_cost(endpoint, units, label, batch)
        return out
    job = _http("POST", f"https://queue.fal.run/{endpoint}", payload)
    log_cost(endpoint, units, label, batch, request=job["response_url"])
    return _wait(job["status_url"], job["response_url"])


def download(url: str, dest: pathlib.Path) -> None:
    """Save a result file. Refuses to overwrite: generated media is never replaced in place."""
    dest = pathlib.Path(dest)
    if dest.exists():
        raise FalError(f"{dest} exists; choose a new name")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=300) as r, open(dest, "wb") as f:
        f.write(r.read())
