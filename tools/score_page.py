"""A local page for scoring candidate pictures, one at a time, from the keyboard.

    python tools/score_page.py --pictures media/candidates --list prompts/candidates-v1.json \
        --scores scores/candidates-v1.json

Pictures are shown in a shuffled order and without their file names, so that pictures from different models
can be judged without knowing which made which. Every score is written to the scores file at once.
The server listens on this machine only.
"""
import argparse
import datetime
import json
import mimetypes
import os
import pathlib
import random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

PICTURE_TYPES = {".png", ".jpg", ".jpeg", ".webp"}
PAGE = pathlib.Path(__file__).with_name("score_page.html")


def list_candidates(folder, subjects):
    """The pictures in `folder`, each with the subject its file name starts with (id None when there is none).

    `01-jar.png` and `01-jar-b.png` both belong to the subject `01-jar`.
    """
    by_length = sorted(subjects, key=lambda s: -len(s["id"]))
    out = []
    for p in sorted(pathlib.Path(folder).iterdir()):
        if p.suffix.lower() not in PICTURE_TYPES or not p.is_file():
            continue
        subject = next((s for s in by_length if p.stem == s["id"] or p.stem.startswith(s["id"] + "-")), None)
        row = {"file": p.name, "id": None}
        if subject:
            row.update({k: subject[k] for k in ("id", "name_ko", "name_en", "name_zh", "kind") if k in subject})
        out.append(row)
    return out


def blind_order(files, seed):
    """The same shuffle of the same set of files every time, whatever order they come in."""
    files = sorted(files)
    random.Random(seed).shuffle(files)
    return files


def load_scores(path):
    path = pathlib.Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_score(path, file, score, wrong, note):
    """Set the score (0 to 5; 0 means not scored) of one picture and write the whole file again."""
    if type(score) is not int or not 0 <= score <= 5:
        raise ValueError("score must be a whole number from 0 to 5")
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    scores = load_scores(path)
    scores[file] = {"score": score, "wrong": bool(wrong), "note": str(note),
                    "at": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(scores, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(part, path)
    return scores


def make_server(folder, subjects, scores_path, port=8765, seed=1, lang="zh"):
    folder = pathlib.Path(folder)

    def current():
        rows = {c["file"]: c for c in list_candidates(folder, subjects)}
        return [rows[f] for f in blind_order(rows, seed)]

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, status, body, kind="application/json"):
            if not isinstance(body, bytes):
                body = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = unquote(urlparse(self.path).path)
            if path == "/":
                page = PAGE.read_text(encoding="utf-8").replace("__LANG__", lang)
                return self._send(200, page.encode("utf-8"), "text/html; charset=utf-8")
            if path == "/api/candidates":
                return self._send(200, {"candidates": current(), "scores": load_scores(scores_path)})
            if path.startswith("/img/"):
                name = path[len("/img/"):]
                if name in {c["file"] for c in current()}:      # only what the listing shows, by exact name
                    kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
                    return self._send(200, (folder / name).read_bytes(), kind)
            self._send(404, {"error": "not found"})

        def do_POST(self):
            if urlparse(self.path).path != "/api/score":
                return self._send(404, {"error": "not found"})
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                if body["file"] not in {c["file"] for c in current()}:
                    raise ValueError("no such picture")
                save_score(scores_path, body["file"], body["score"], body.get("wrong", False),
                           body.get("note", ""))
            except (ValueError, KeyError, TypeError) as e:
                return self._send(400, {"error": str(e)})
            self._send(200, {"ok": True})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pictures", type=pathlib.Path, required=True, help="folder with the candidate pictures")
    ap.add_argument("--list", type=pathlib.Path, required=True, help="the candidate list (prompts/candidates-v*.json)")
    ap.add_argument("--scores", type=pathlib.Path, required=True, help="where the scores are kept (JSON)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--seed", type=int, default=1, help="another number gives another order")
    ap.add_argument("--lang", choices=("zh", "en"), default="zh")
    args = ap.parse_args(argv)
    subjects = json.loads(args.list.read_text(encoding="utf-8"))["subjects"]
    server = make_server(args.pictures, subjects, args.scores, args.port, args.seed, args.lang)
    print(f"http://127.0.0.1:{server.server_address[1]}/   (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
