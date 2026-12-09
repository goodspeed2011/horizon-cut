"""Have a listening model describe pieces of music without being told what they are. COSTS MONEY.

    FAL_BATCH_CAP_USD=0.30 python tools/blind_listen.py OUT.json LABEL=FILE [LABEL=FILE ...] [--batch NAME]
    FAL_BATCH_CAP_USD=0.30 python tools/blind_listen.py listen.json a=draft-a.mp3 b=draft-b.mp3

In: sound files, each with a label of your choosing. Use labels that do not give the piece away (the label is
only used in the answers file and the cost log, it is not sent to the model). --prompt-file replaces the fixed
question with the text of a file.

Out: OUT.json, {"endpoint", "prompt", "answers": {label: answer}}. It must not exist yet. It is written again
after every answer, so that an answer already paid for is on disk when a later call fails or the cap stops the run.

Every piece gets the same question, so that the answers can be compared. Each call goes to
fal-ai/audio-understanding through tools/fal_client.py: priced first (by the 5 seconds of sound, rounded up),
held to FAL_BATCH_CAP_USD for the batch (--batch, default the LISTEN_BATCH environment variable or "L-listen"),
written to costs/cost_log.jsonl. It needs FAL_KEY (see tools/fal_client.py). The sound goes inside the request.
"""
import argparse
import base64
import json
import os
import pathlib
import subprocess

import fal_client

ENDPOINT = "fal-ai/audio-understanding"
PROMPT = ("Listen to this short piece of music and answer plainly, from what you hear only. "
          "1. Genre and style. 2. Every instrument or sound source you can identify, in the order they come in; say which you are "
          "sure of and which you are guessing. 3. Which country or culture does it sound like it comes from, and what in the sound "
          "makes you say so? 4. How is it built over time (what happens when)? 5. Are there vocals or spoken words? "
          "6. Production quality: does it sound like a professionally produced modern pop record? Name anything that sounds "
          "artificial, harsh, muddy, out of tune or out of time. 7. In one sentence: who would this music appeal to?")
MIME = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".aac": "audio/aac", ".ogg": "audio/ogg",
        ".flac": "audio/flac"}


def seconds_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out)


def units_of(seconds):
    """Priced units: one per 5 seconds of sound, rounded up."""
    return float(-(-seconds // 5))


def parse_pieces(items):
    out = []
    for item in items:
        if "=" not in item:
            raise SystemExit(f"{item}: write LABEL=FILE")
        label, path = item.split("=", 1)
        out.append((label, pathlib.Path(path)))
    return out


def listen(out, pieces, batch, prompt=PROMPT):
    """Ask about every (label, path) in turn; write the answers file after each. Returns the answers."""
    out = pathlib.Path(out)
    if out.exists():
        raise SystemExit(f"{out} exists")
    answers = {}
    for label, path in pieces:
        seconds = seconds_of(path)
        url = f"data:{MIME.get(path.suffix.lower(), 'audio/mpeg')};base64," + base64.b64encode(path.read_bytes()).decode()
        result = fal_client.run(ENDPOINT, {"audio_url": url, "prompt": prompt, "detailed_analysis": True},
                                units_of(seconds), f"listen:{label}", batch)
        answers[label] = result.get("output", result)
        out.write_text(json.dumps({"endpoint": ENDPOINT, "prompt": prompt, "answers": answers}, ensure_ascii=False,
                                  indent=1) + "\n", encoding="utf-8")
        print(f"== {label} ({seconds:.1f} s, batch now ${fal_client.batch_spent(batch):.2f})\n{answers[label]}\n",
              flush=True)
    return answers


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", help="answers file to write (must not exist)")
    ap.add_argument("pieces", nargs="+", metavar="LABEL=FILE")
    ap.add_argument("--batch", default=os.environ.get("LISTEN_BATCH", "L-listen"), help="batch the cost is counted under")
    ap.add_argument("--prompt-file", help="a text file whose content replaces the fixed question")
    a = ap.parse_args(argv)
    prompt = pathlib.Path(a.prompt_file).read_text(encoding="utf-8").strip() if a.prompt_file else PROMPT
    listen(a.out, parse_pieces(a.pieces), a.batch, prompt)


if __name__ == "__main__":
    main()
