"""Turn locked start frames into short moving clips with an image-to-video model on fal.

    FAL_BATCH_CAP_USD=1.72 python tools/gen_video.py prompts/motion-v1.json --ids h10-ramyeon \
        --model veo-lite --frames media/start-frames --out media/video-raw --batch C-video-compare

The start frame is the locked 1920 x 1080 picture of a shot (`<id>.png` or `<id>.jpg` in --frames); it goes to
the model inside the request. The motion list says, per shot, what moves; the rules that hold for every shot
(a camera that does not move, no cuts, no lettering) are written once in the list and added to each prompt.
Every call goes through tools/fal_client.py: priced first, held to the batch cap, written to
costs/cost_log.jsonl. A clip never replaces an existing file: a taken name gets the next letter.

`--dry-run` prints what each call would cost and sends nothing.

`--end-same` (models that take an end frame) gives the start frame as the last frame too. The clip is then
named `<id>-<model>-ends.mp4`.

If the wait for a clip is lost (the network went down while the model was working), the request is still paid
for and its result is still there. `--collect ADDRESS` with the one shot id fetches it by the address of the
request, which is in the error message and in costs/requests.local.jsonl (a file that stays out of git),
instead of making and paying for the clip again.
"""
import argparse
import base64
import json
import pathlib
import string

import fal_client

FRAME = (1280, 720)        # what the token-priced model renders at "720p"


def _veo(prompt, uri, seconds):
    return {"prompt": prompt, "image_url": uri, "duration": f"{seconds}s", "resolution": "1080p",
            "aspect_ratio": "16:9", "generate_audio": False}


def _kling(prompt, uri, seconds):
    return {"prompt": prompt, "start_image_url": uri, "duration": seconds, "resolution": "720p"}


def _seedance(prompt, uri, seconds):
    return {"prompt": prompt, "image_url": uri, "duration": str(seconds), "resolution": "720p",
            "generate_audio": False}


def _seedance_full(prompt, uri, seconds, end_uri=None):
    payload = _seedance(prompt, uri, seconds)
    if end_uri:
        payload["end_image_url"] = end_uri
    return payload


def _happy_wan(prompt, uri, seconds, end_uri=None):
    payload = {"prompt": prompt, "start_image_url": uri, "duration": seconds, "resolution": "720p",
               "aspect_ratio": "16:9", "audio": False}
    if end_uri:
        payload["end_image_url"] = end_uri
    return payload


def _tokens_k(seconds):
    return FRAME[0] * FRAME[1] * seconds * 24 / 1024 / 1000


def _tokens_k_as_listed(seconds):
    """The full Seedance model at 720p. Its page gives about $0.473 a second at $0.0214 per thousand tokens,
    a little more than a 1280 x 720 frame comes to, so the cap and the cost log count the larger figure."""
    return seconds * 0.473 / 0.0214


def _seconds_720p_of_480p(seconds):
    """fal's price list gives this model one price, the second at 480p. A second at 720p is billed as two
    of them (and one at 1080p as four), so that is what the cap and the cost log have to count."""
    return seconds * 2.0


# name: endpoint, payload builder, clip lengths allowed (seconds), default length, units the price is counted in
MODELS = {
    "veo-lite": ("fal-ai/veo3.1/lite/image-to-video", _veo, (4, 6, 8), 4, float),
    "kling-flash": ("kling/v4/flash/image-to-video", _kling, tuple(range(3, 21)), 3, float),
    "seedance-flash": ("bytedance/seedance-2.5/flash/image-to-video", _seedance, tuple(range(4, 31)), 4, _tokens_k),
    "seedance-720p": ("bytedance/seedance-2.5/us/image-to-video", _seedance_full, tuple(range(4, 31)), 4,
                      _tokens_k_as_listed),
    "happy-wan-720p": ("alibaba/happy-wan/image-to-video", _happy_wan, tuple(range(2, 46)), 2, _seconds_720p_of_480p),
}
END_FRAME = {"happy-wan-720p", "seedance-720p"}     # models that can be given the last frame of the clip as well as the first


def request(model, prompt, uri, seconds=None, end_uri=None):
    """(endpoint, payload, priced units) for one clip. end_uri: the picture the clip has to end on."""
    if model not in MODELS:
        raise ValueError(f"unknown model {model!r}: choose one of {', '.join(MODELS)}")
    endpoint, build, allowed, default, units = MODELS[model]
    seconds = default if seconds is None else seconds
    if seconds not in allowed:
        raise ValueError(f"{model} makes clips of {allowed[0]} to {allowed[-1]} s ({allowed}), not {seconds}")
    if end_uri is None:
        return endpoint, build(prompt, uri, seconds), units(seconds)
    if model not in END_FRAME:
        raise ValueError(f"{model} takes no end frame: choose one of {', '.join(sorted(END_FRAME))}")
    return endpoint, build(prompt, uri, seconds, end_uri), units(seconds)


def motion_prompt(shot, common):
    return " ".join(p for p in (shot["motion"].strip(), common.strip()) if p)


def data_uri(path):
    path = pathlib.Path(path)
    kind = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}[path.suffix.lower()]
    return f"data:{kind};base64," + base64.b64encode(path.read_bytes()).decode()


def out_path(folder, shot_id, model):
    """`<id>-<model>.mp4`, or the first free `<id>-<model>-b.mp4`, `-c`, ..."""
    folder = pathlib.Path(folder)
    for suffix in [""] + [f"-{c}" for c in string.ascii_lowercase[1:]]:
        p = folder / f"{shot_id}-{model}{suffix}.mp4"
        if not p.exists():
            return p
    raise FileExistsError(f"no free name left for {shot_id}")


def video_url(result):
    return result["video"]["url"]


def start_frame(folder, shot_id):
    for ext in (".png", ".jpg", ".jpeg"):
        p = pathlib.Path(folder) / f"{shot_id}{ext}"
        if p.exists():
            return p
    raise FileNotFoundError(f"no start frame for {shot_id} in {folder}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("list", type=pathlib.Path, help="motion list (prompts/motion-v*.json)")
    ap.add_argument("--ids", nargs="+", required=True)
    ap.add_argument("--model", required=True, choices=sorted(MODELS))
    ap.add_argument("--seconds", type=int)
    ap.add_argument("--frames", type=pathlib.Path, required=True)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--batch", required=True)
    ap.add_argument("--end-same", action="store_true",
                    help="give the start frame as the end frame too, so the clip comes back to where it began")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--collect", metavar="ADDRESS", help="fetch the clip of a request made earlier (one shot id)")
    args = ap.parse_args(argv)
    if args.collect and len(args.ids) != 1:
        raise SystemExit("--collect takes the address of one request, so name exactly one shot id")
    data = json.loads(args.list.read_text(encoding="utf-8"))
    by_id = {s["id"]: s for s in data["shots"]}
    missing = [i for i in args.ids if i not in by_id]
    if missing:
        raise SystemExit(f"not in the list: {', '.join(missing)}")
    for i in args.ids:
        frame = start_frame(args.frames, i)
        uri = data_uri(frame)
        endpoint, payload, units = request(args.model, motion_prompt(by_id[i], data.get("common", "")),
                                           uri, args.seconds, uri if args.end_same else None)
        name = args.model + ("-ends" if args.end_same else "")     # what the clip and its log line are called
        if args.dry_run:
            unit_price, unit = fal_client.price(endpoint)
            print(f"{i}: {name}, {units:g} x ${unit_price:g} per {unit} = ${units * unit_price:.2f}")
            continue
        if args.collect:
            result = fal_client.collect(args.collect)
            if not fal_client.logged(args.collect):
                fal_client.log_cost(endpoint, units, f"{i}:{name}", args.batch, request=args.collect)
        else:
            result = fal_client.run(endpoint, payload, units, f"{i}:{name}", args.batch)
        dest = out_path(args.out, i, name)
        fal_client.download(video_url(result), dest)
        print(f"{dest.name}: batch {args.batch} now ${fal_client.batch_spent(args.batch):.2f}", flush=True)


if __name__ == "__main__":
    main()
