"""Work out the lock crop for a set of stills and write it down as a recipe.

    python tools/lock_recipe.py media/stills/*.png --out edits/lock-v1.json

The recipe is a list with one row per picture: where its arc is, and the crop that puts the top of the arc on
the line. The crops are then applied by PostLumina, one job for the whole set, each picture with its own
rectangle (see docs/REPLICATE.md).
Each row also says what is wrong with the picture by the rules in docs/rules.md ("problems"), so a batch of
new pictures can be screened before anyone looks at them.
--hints is a JSON object keyed by file name, with the same keys as measure_film.py takes per shot, plus
"zoom", "top": [x, y] (shares of the picture), which sets the lock point by hand, and "extend_top": true,
which lets a flat backdrop be continued upward (the row then has "pad_top", and its crop is in the taller picture).
"""
import argparse
import json
import math
import pathlib

import numpy as np

from arc import find_arc
from lock import lock_crop

RADIUS = (0.3, 1.5)      # allowed radius of the arc, in widths of the locked frame: a moon, not a ball, not a horizon
HORIZON = (0.85, 3.7)    # the same for a film whose arc is a horizon (measured in the reference: 0.89 to 3.56)
MAX_ZOOM = 1.5           # enlarging a crop by more than this looks soft
MAX_EXTEND = 0.2         # a flat backdrop may be continued upward by at most this share of the picture height
SAME_ARC = 0.08          # a hand lock point further than this from the traced top belongs to another outline
BAND = 0.7               # the grain of the new rows comes from this share of the rows above the arc


def recipe_row(img, name, out_w=1920, out_h=1080, line=0.5, centre=0.5, zoom=None, top=None, extend_top=False,
               radius=RADIUS, **hint):
    """One row of the recipe. `top` (x, y as shares of the picture) sets the lock point by hand, for a picture
    whose outline has something standing on its top (a rim, a knob) that misleads the trace.

    `extend_top` is for a picture whose arc sits high against one flat backdrop: instead of cropping tighter
    and enlarging, the backdrop is continued upward by `pad_top` rows (`tools/backdrop.py`), and the crop is
    given in that taller picture. Only as many rows are added as the largest crop needs."""
    h, w = img.shape[:2]
    arc = find_arc(img, **hint)
    if arc is None and top is None:
        return {"file": name, "width": w, "height": h, "arc": None, "crop": None, "zoom": None,
                "radius": None, "problems": ["no arc found"]}
    top_x, top_y = (top[0] * w - 0.5, top[1] * h - 0.5) if top is not None else (arc.top_x, arc.top_y)
    if top is not None and arc is not None and math.hypot((arc.top_x - top_x) / w, (arc.top_y - top_y) / h) > SAME_ARC:
        arc = None                                       # the trace found another outline; its size says nothing
    pad = 0
    if extend_top:
        roomy = lock_crop(top_x, top_y + h, w, 2 * h, out_w, out_h, line, centre, zoom)   # as if there were sky to spare
        pad = min(max(0, h - roomy.y), round(MAX_EXTEND * h))
    crop = lock_crop(top_x, top_y + pad, w, h + pad, out_w, out_h, line, centre, zoom)
    allowed, horizon = radius, radius[0] >= HORIZON[0]
    radius, enlarged = (arc.r / crop.w if arc is not None else None), crop.zoom(out_w)
    problems = []
    if radius is not None and radius < allowed[0]:
        problems.append(f"arc too tight: radius {radius:.2f} frame widths, the subject is a "
                        + ("dome in the middle of the frame, not a horizon" if horizon else "small ball in the frame"))
    elif radius is not None and radius > allowed[1]:
        problems.append(f"arc too flat: radius {radius:.2f} frame widths, it reads as a "
                        + ("straight line" if horizon else "horizon, not as a moon"))
    if enlarged > MAX_ZOOM:
        problems.append(f"enlarged {enlarged:.2f} times: the top of the arc is far from the middle, "
                        f"or the picture is small")
    found = {"x": (top_x + 0.5) / w, "y": (top_y + 0.5) / h, "r": arc.r / w if arc is not None else None,
             "score": round(arc.score, 3) if arc is not None else None,
             "support": round(arc.support, 3) if arc is not None else None}
    if top is not None:
        found["by_hand"] = True
    return {"file": name, "width": w, "height": h, "arc": found, "pad_top": pad,
            "pad_band": max(1, int(BAND * top_y)) if pad else 0,
            "crop": {"x": crop.x, "y": crop.y, "w": crop.w, "h": crop.h},
            "zoom": enlarged, "radius": radius, "problems": problems}


def main():
    from PIL import Image
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pictures", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--line", type=float, default=0.5)
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--hints")
    ap.add_argument("--arc", choices=("moon", "horizon"), default="moon",
                    help="which radius range the pictures are held to")
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    if out.exists():
        ap.error(f"{out} exists; choose a new name")
    out_w, out_h = (int(v) for v in args.size.split("x"))
    hints = json.loads(pathlib.Path(args.hints).read_text()) if args.hints else {}
    rows = []
    for p in args.pictures:
        p = pathlib.Path(p)
        hint = {k: v for k, v in hints.get(p.name, {}).items() if k in ("y_range", "x_range", "pick")}
        img = np.asarray(Image.open(p).convert("RGB"))
        rows.append(recipe_row(img, p.name, out_w, out_h, args.line, zoom=hints.get(p.name, {}).get("zoom"),
                               top=hints.get(p.name, {}).get("top"),
                               extend_top=bool(hints.get(p.name, {}).get("extend_top")),
                               radius=HORIZON if args.arc == "horizon" else RADIUS, **hint))
        r = rows[-1]
        print(f"{p.name}: " + ("no arc found" if r["arc"] is None else
                               f"arc top at {r['arc']['y']:.4f} of the height, crop {r['crop']}, zoom {r['zoom']:.3f}"
                               + (f", backdrop extended by {r['pad_top']} rows" if r["pad_top"] else "")
                               + "".join(f"\n    ! {x}" for x in r["problems"])))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"line": args.line, "size": [out_w, out_h], "pictures": rows}, indent=1) + "\n")


if __name__ == "__main__":
    main()
