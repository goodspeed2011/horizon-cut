"""Scratch: what the per-shot grade (ffmpeg eq + vignette, as film_graph will write them) does to the middle frames.
Run from the repository root:
    GAUGE_SCRATCH=<folder> python history/builders/grade_sim.py TABLE.json NAME [places whose shots stay ...]

TABLE.json is {shot id: [lift, saturation, vignette]}. The middle frame of every shot of version 3 is read from
<folder>/v3-mids.npy, an array of pictures in the order of edits/cut-v3.json, which has to be there already:
no script in this folder writes it. The order found and two sheets of the graded frames are written into <folder>
as NAME-order.json, NAME-1.jpg and NAME-2.jpg. Without GAUGE_SCRATCH the folder is the system's temporary one."""
import json, os, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, "tools")
import cut_contrast as cc
S = os.environ.get("GAUGE_SCRATCH") or tempfile.gettempdir()

def eq_numbers(lift):
    """contrast and brightness that keep video black (16) and white (235) where they are under eq's gamma."""
    lo, hi = (16 / 255) ** lift, (235 / 255) ** lift
    c = (hi - lo) / ((235 - 16) / 255)
    return c, lo - c * (16 / 255 - 0.5) - 0.5

def grade(rgb, lift=1.0, sat=1.0, vig=0.0):
    x = rgb.astype(np.float64)
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    y = 16 + (0.2126 * r + 0.7152 * g + 0.0722 * b) * 219 / 255
    cb = 128 + (b - (y - 16) * 255 / 219) / 1.8556 * 224 / 255
    cr = 128 + (r - (y - 16) * 255 / 219) / 1.5748 * 224 / 255
    h, w = y.shape
    if vig:
        yy, xx = np.mgrid[0:h, 0:w]
        d = np.hypot(xx - w / 2, yy - h / 2) / np.hypot(w / 2, h / 2)
        f = np.cos(vig * d) ** 4
        y, cb, cr = y * f, (cb - 128) * f + 128, (cr - 128) * f + 128
    c, br = eq_numbers(lift)
    v = np.clip(c * (y / 255 - 0.5) + 0.5 + br, 0, None)
    y = np.clip(256 * v ** (1 / lift), 0, 255)
    cb, cr = sat * (cb - 128) + 128, sat * (cr - 128) + 128
    yl = (y - 16) * 255 / 219
    r = yl + 1.5748 * (cr - 128) * 255 / 224
    b = yl + 1.8556 * (cb - 128) * 255 / 224
    g = (yl - 0.2126 * r - 0.0722 * b) / 0.7152
    return np.clip(np.stack([r, g, b], axis=-1), 0, 255).astype(np.uint8)

if __name__ == "__main__":
    table = json.load(open(sys.argv[1]))                  # id -> [lift, sat, vignette]
    keep = [int(v) for v in sys.argv[3:]] if len(sys.argv) > 3 else [0, 1, 2, 36, 37]
    cut = json.load(open("edits/cut-v3.json"))
    mids = np.load(S + "/v3-mids.npy")
    ids = [s["id"] for s in cut["shots"]]
    out = np.stack([grade(mids[k], *table.get(ids[k], [1, 1, 0])) for k in range(len(ids))])
    col = np.array([cc.lab(f).reshape(-1, 3).mean(axis=0) for f in out])
    cc.report("graded, old order", col)
    order = cc.arrange(col, [s["frames"] for s in cut["shots"]], keep, 45.0, rounds=40000)
    cc.report("graded, arranged", col[order])
    c, l = cc.jumps(col[order])
    print("L in order:", " ".join(f"{v:.0f}" for v in col[order, 0]))
    print("order:", " ".join(f"{n}:{ids[k][4:]}" for n, k in enumerate(order)))
    json.dump({"order": [int(k) for k in order], "ids": [ids[k] for k in order]}, open(S + f"/{sys.argv[2]}-order.json", "w"))
    W, H = 384, 216
    for part in range(2):
        ks = order[part * 20:part * 20 + 20]
        sheet = Image.new("RGB", (5 * W, 4 * H))
        for i, k in enumerate(ks):
            im = Image.fromarray(out[k]).resize((W, H), Image.LANCZOS)
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, 150, 14], fill=(0, 0, 0))
            d.text((3, 1), f"{part * 20 + i} {ids[k][:14]} L{col[k, 0]:.0f}", fill=(255, 255, 255))
            sheet.paste(im, ((i % 5) * W, (i // 5) * H))
        sheet.save(f"{S}/{sys.argv[2]}-{part + 1}.jpg", quality=90)
