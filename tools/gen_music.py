"""Make the raw sounds of the film with a music model on fal, one file per entry of the sound list.

    FAL_BATCH_CAP_USD=0.40 python tools/gen_music.py prompts/sound-v1.json --ids janggu jing \
        --out media/sound-raw --batch E-sound

The list says what each raw sound is for. The model gives about half a minute of sound per call; the film uses
what tools/sound.py cuts out of it (single strokes and notes, or whole bars of a piece), not the piece as it
comes. Every call goes through tools/fal_client.py: priced first, held to the batch cap, written to
costs/cost_log.jsonl. A file never replaces an existing one: a taken name gets the next letter.

An entry is {"id", "use", "prompt"} for the model named below. It may name another model and what that model
needs: "endpoint", "request" (fields sent with the prompt, or instead of it when there is no prompt) and
"units" (how many of the model's priced units one call is, for a model priced by the minute; 1 if left out).
"""
import argparse
import json
import pathlib
import string

import fal_client

ENDPOINT = "fal-ai/lyria3"


def endpoint(stem):
    return stem.get("endpoint", ENDPOINT)


def units(stem):
    return stem.get("units", 1)


def payload(stem):
    return {**({"prompt": stem["prompt"]} if "prompt" in stem else {}), **stem.get("request", {})}


def out_path(folder, stem_id):
    folder = pathlib.Path(folder)
    for suffix in [""] + [f"-{c}" for c in string.ascii_lowercase[1:]]:
        p = folder / f"{stem_id}{suffix}.mp3"
        if not p.exists():
            return p
    raise FileExistsError(f"no free name left for {stem_id}")


def audio_url(result):
    return result["audio"]["url"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("list", type=pathlib.Path)
    ap.add_argument("--ids", nargs="+", required=True)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--batch", required=True)
    args = ap.parse_args(argv)
    by_id = {s["id"]: s for s in json.loads(args.list.read_text(encoding="utf-8"))["stems"]}
    missing = [i for i in args.ids if i not in by_id]
    if missing:
        raise SystemExit(f"not in the list: {', '.join(missing)}")
    for i in args.ids:
        result = fal_client.run(endpoint(by_id[i]), payload(by_id[i]), units(by_id[i]), f"sound:{i}", args.batch)
        dest = out_path(args.out, i)
        fal_client.download(audio_url(result), dest)
        note = (result.get("lyrics") or "").strip().replace("\n", " ")[:300]
        print(f"{dest.name}: batch {args.batch} now ${fal_client.batch_spent(args.batch):.2f}\n    {note}", flush=True)


if __name__ == "__main__":
    main()
