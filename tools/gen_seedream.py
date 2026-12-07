"""Make candidate pictures with Seedream 5.5 from the candidate list, one picture per subject.

    FAL_BATCH_CAP_USD=0.54 python tools/gen_seedream.py prompts/candidates-v1.json --ids 01-dalhangari 02-daereungwon \
        --out media/candidates --batch A-seedream-v1

The prompt is the same one the sheet gives (tools/prompt_sheet.py), so pictures from different models can be
compared fairly. Every call goes through tools/fal_client.py: priced first, held to the batch cap, written to
costs/cost_log.jsonl. A picture never replaces an existing file: a taken name gets the next letter.
"""
import argparse
import json
import pathlib
import string

import fal_client
from prompt_sheet import LATEST, compose

ENDPOINT = "bytedance/seedream/v5.5/text-to-image"
SIZE = {"width": 3840, "height": 2160}          # 16:9 at the model's largest size (8,294,400 pixels)


def payload(entry, version=LATEST):
    return {"prompt": compose(entry, version), "image_size": dict(SIZE), "num_images": 1,
            "output_format": "png", "watermark": False}


def out_path(folder, subject_id):
    """`<id>-seedream.png`, or the first free `<id>-seedream-b.png`, `-c`, ..."""
    folder = pathlib.Path(folder)
    for suffix in [""] + [f"-{c}" for c in string.ascii_lowercase[1:]]:
        p = folder / f"{subject_id}-seedream{suffix}.png"
        if not p.exists():
            return p
    raise FileExistsError(f"no free name left for {subject_id}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("list", type=pathlib.Path)
    ap.add_argument("--ids", nargs="+", required=True)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--batch", required=True)
    args = ap.parse_args(argv)
    data = json.loads(args.list.read_text(encoding="utf-8"))
    by_id = {e["id"]: e for e in data["subjects"]}
    missing = [i for i in args.ids if i not in by_id]
    if missing:
        raise SystemExit(f"not in the list: {', '.join(missing)}")
    for i in args.ids:
        result = fal_client.run(ENDPOINT, payload(by_id[i], data.get("version", 1)), 1, i, args.batch)
        image = result["images"][0]
        dest = out_path(args.out, i)
        fal_client.download(image["url"], dest)
        print(f"{dest.name}: {image.get('width')}x{image.get('height')}, "
              f"batch {args.batch} now ${fal_client.batch_spent(args.batch):.2f}", flush=True)


if __name__ == "__main__":
    main()
