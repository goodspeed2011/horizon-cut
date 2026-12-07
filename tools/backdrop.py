"""Continue the flat backdrop of a picture upward.

Some pictures have their arc high in the frame. Locking them by cropping alone would enlarge them by more
than the rules allow, and would cut away most of the subject. Where the subject stands against one flat
backdrop, new rows are added above the picture instead, and the crop is taken from the taller picture.

The new rows take their broad colour from the top of the picture and their grain from a band of rows just
below it, mirrored back and forth. So they neither streak (as repeating the top row would) nor show a seam,
and a backdrop that darkens downward is not mirrored into a stripe. A patch of light or shade that touches
the top edge fades out over the first rows instead of running up as a band. The band must hold backdrop only.

    python tools/backdrop.py edits/lock-v1.json --stills media/stills --out media/extended

writes the taller picture for every row of the lock recipe that has "pad_top". Existing files are not
overwritten. `tools/render_cut.py` does the same in memory.
"""
import argparse
import json
import pathlib
import sys

import numpy as np
from PIL import Image, ImageFilter

GRAIN_BLUR = 6          # pixels; anything finer than this counts as grain, anything broader as colour
EVEN_BLUR = 90          # pixels; how far the colour of the top row is evened out sideways in the new rows
FADE = 48               # rows over which the top row's light and shade fade into that even tone


def extend_top(img, pad, band=None):
    """`img` with `pad` new rows of backdrop above it. `band` is how many rows from the top are backdrop only."""
    if not pad:
        return img
    a = np.asarray(img.convert("RGB"), np.float64)
    band = max(1, min(band or a.shape[0], a.shape[0]))
    slab = a[:band + 4 * GRAIN_BLUR]                     # blurred with some rows to spare, so the band has no edge
    broad = np.asarray(Image.fromarray(np.rint(slab).astype(np.uint8)).filter(ImageFilter.GaussianBlur(GRAIN_BLUR)),
                       np.float64)[:band]
    grain = a[:band] - broad
    k = np.arange(pad) % (2 * band)                      # row k is k + 1 rows above the old top
    rows = np.where(k < band, k, 2 * band - 1 - k)       # 0 .. band-1, band-1 .. 0, and again
    edge = np.repeat(np.rint(broad[:1]).astype(np.uint8), 3, axis=0)
    even = np.asarray(Image.fromarray(edge).filter(ImageFilter.GaussianBlur(EVEN_BLUR)), np.float64)[1]
    t = np.clip((np.arange(pad) + 1) / FADE, 0.0, 1.0)
    t = (t * t * (3 - 2 * t))[:, None, None]             # light and shade at the old top fade into an even tone
    new = (1 - t) * broad[0][None] + t * even[None] + grain[rows]
    out = np.concatenate([new[::-1], a])
    return Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("recipe", help="lock recipe written by tools/lock_recipe.py")
    ap.add_argument("--stills", required=True, help="folder with the original pictures")
    ap.add_argument("--out", required=True, help="folder for the taller pictures")
    args = ap.parse_args(argv)
    rows = [p for p in json.loads(pathlib.Path(args.recipe).read_text(encoding="utf-8"))["pictures"]
            if p.get("pad_top")]
    out = pathlib.Path(args.out)
    taken = [p["file"] for p in rows if (out / p["file"]).exists()]
    if taken:
        sys.exit(f"{out / taken[0]} exists; nothing was written")
    out.mkdir(parents=True, exist_ok=True)
    for p in rows:
        taller = extend_top(Image.open(pathlib.Path(args.stills) / p["file"]), p["pad_top"], p.get("pad_band"))
        taller.save(out / p["file"])
        print(f"{p['file']}: {p['pad_top']} rows added, now {taller.width} x {taller.height}")


if __name__ == "__main__":
    main()
