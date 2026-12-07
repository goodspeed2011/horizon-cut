"""Render a cut file to an mp4, or single frames to PNG.

    python tools/render_cut.py edits/cut-v1.json --lock edits/lock-v1.json --stills media/stills --out renders/cut-v1.mp4
    python tools/render_cut.py edits/cut-v1.json --lock ... --stills ... --frame 0 --frame 130 --frames-out folder

The cut file lists shots (a picture from the lock recipe, a length in frames, an optional slow push), an
optional caption of words that appear one by one, and an optional end: the full moon shrinks onto the circle of
ㅎ and the strokes of 한국 are drawn around it. Every shot frame is cut from the original picture with the
recipe's crop and resized once. Nothing that exists is overwritten.
"""
import argparse
import json
import math
import pathlib
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import backdrop
import wordmark

FADE_FRAMES = 4
DISC_INSET = 0.97          # the cut-out circle is this share of the detected radius
DISC_PAD = 256             # black border added round the moon picture so a cut-out never reads past its edge
EDGE = 2.0                 # soft edge of the cut-out, in pixels


class CutError(Exception):
    pass


# ---- pure functions ----

def ease(t):
    """Cubic ease in and out, 0 to 1."""
    t = min(max(t, 0.0), 1.0)
    return 4 * t ** 3 if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def parse_colour(text):
    text = text.lstrip("#")
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def frame_count(cut):
    return sum(s["frames"] for s in cut["shots"]) + (cut["end"]["frames"] if cut.get("end") else 0)


def locate(cut, n):
    """Which part a film frame belongs to: ("shot", shot index, local frame) or ("end", None, local frame)."""
    if n < 0:
        raise IndexError(n)
    for i, s in enumerate(cut["shots"]):
        if n < s["frames"]:
            return "shot", i, n
        n -= s["frames"]
    if cut.get("end") and n < cut["end"]["frames"]:
        return "end", None, n
    raise IndexError(f"frame {n} is past the end of the film")


def arc_top(crop, line, centre):
    """The point of the crop (source pixels) that maps to (centre, line) of the output."""
    return crop["x"] + centre * crop["w"], crop["y"] + line * crop["h"]


def source_window(crop, line, centre, push, local, frames):
    """The window of the source picture (x, y, w, h, floats) that fills the output at a local frame.

    The scale grows linearly from 1 to 1 + push over the shot, about the arc top, so the window shrinks towards
    that point and the arc top keeps the same share of it."""
    t = local / (frames - 1) if frames > 1 else 0.0
    k = 1.0 + push * t
    if k == 1.0:
        return crop["x"], crop["y"], crop["w"], crop["h"]
    ax, ay = arc_top(crop, line, centre)
    return ax - (ax - crop["x"]) / k, ay - (ay - crop["y"]) / k, crop["w"] / k, crop["h"] / k


def caption_state(caption, frame):
    """(word index, word, opacity) of every word visible at a film frame."""
    if frame >= caption["until"]:
        return []
    out = []
    for i, (word, start) in enumerate(zip(caption["words"], caption["starts"])):
        if frame >= start:
            out.append((i, word, min((frame - start + 1) / FADE_FRAMES, 1.0)))
    return out


def caption_positions(widths, gap, frame_w):
    """Left x of each word when the words are set in one line, centred, with `gap` between them."""
    total = sum(widths) + gap * (len(widths) - 1)
    x = (frame_w - total) / 2
    out = []
    for w in widths:
        out.append(x)
        x += w + gap
    return out


def detect_disc(img, level=0.35):
    """Centre and radius of the bright disc in a picture: the box around the pixels brighter than `level` of the
    brightest, so dark craters inside do not matter."""
    luma = np.asarray(img, np.float64).mean(axis=2)
    ys, xs = np.nonzero(luma > level * luma.max())
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    return (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0 + y1 - y0) / 4


def end_disc(cut, local):
    """Centre x, centre y and radius, in output pixels, of the moon at a local frame of the end."""
    end, (w, h) = cut["end"], cut["size"]
    r0 = end["start_radius"] * w
    start = (cut["centre"] * w, cut["line"] * h + r0, r0)
    goal = wordmark.layout((w, h), end["unit"]).circle
    a, b = end["move"]
    f = ease((local - a) / (b - a)) if b > a else float(local >= b)
    return tuple(s + (g - s) * f for s, g in zip(start, goal))


def draw_progress(end, local):
    a, b = end["draw"]
    return min(max((local - a) / (b - a), 0.0), 1.0)


def parse_range(text, total):
    """First and last film frame of the part to render, both included. No text means the whole film."""
    if text is None:
        return 0, total - 1
    try:
        first, last = (int(v) for v in text.split("-"))
    except ValueError:
        raise CutError(f"--range takes FIRST-LAST in film frames, not {text!r}") from None
    if not 0 <= first <= last < total:
        raise CutError(f"range {first}-{last} is not inside the film (0 to {total - 1})")
    return first, last


def ffmpeg_cmd(size, fps, out):
    """Encoder command reading packed rgb24 frames from stdin. There is no overwrite flag on purpose."""
    return ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
            "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14",
            "-preset", "slow", "-movflags", "+faststart", str(out)]


def check_inputs(cut, lock, stills):
    """Fail early, naming what is missing, if a picture is not in the recipe or not in the stills folder."""
    rows = {p["file"]: p for p in lock["pictures"]}
    for s in cut["shots"]:
        row = rows.get(s["file"])
        if row is None or not row.get("crop"):
            raise CutError(f"{s['file']} has no crop in the lock recipe")
        if not (pathlib.Path(stills) / s["file"]).is_file():
            raise CutError(f"{s['file']} is not in the stills folder")
    if cut.get("end") and not (pathlib.Path(stills) / cut["end"]["disc"]).is_file():
        raise CutError(f"{cut['end']['disc']} is not in the stills folder")


def check_font(cut, font):
    if cut.get("caption") and not font:
        raise CutError("the cut has a caption, so a font is needed: pass --font PATH (and --font-index N for .ttc)")


# ---- drawing ----

class Renderer:
    def __init__(self, cut, lock, stills, font=None, font_index=0):
        self.cut, self.stills = cut, pathlib.Path(stills)
        self.size = tuple(cut["size"])
        self.crops = {p["file"]: p["crop"] for p in lock["pictures"]}
        self.pads = {p["file"]: (p.get("pad_top", 0), p.get("pad_band")) for p in lock["pictures"]}
        self.bg = parse_colour(cut["background"])
        self._cache = (None, None)
        self.disc = None
        if cut.get("end"):
            img = self._load(cut["end"]["disc"])
            self.disc = (img,) + detect_disc(np.asarray(img))
            self.disc_padded = Image.new("RGB", (img.width + 2 * DISC_PAD, img.height + 2 * DISC_PAD), (0, 0, 0))
            self.disc_padded.paste(img, (DISC_PAD, DISC_PAD))
        self.font = None
        if cut.get("caption"):
            h = round(cut["caption"]["height"] * self.size[1])
            self.font = ImageFont.truetype(str(font), h, index=font_index)

    def _load(self, name):
        if self._cache[0] != name:
            pad, band = self.pads.get(name, (0, None))
            self._cache = (name, backdrop.extend_top(Image.open(self.stills / name).convert("RGB"), pad, band))
        return self._cache[1]

    def shot_frame(self, index, local):
        shot = self.cut["shots"][index]
        window = source_window(self.crops[shot["file"]], self.cut["line"], self.cut["centre"],
                               shot.get("push", 0.0), local, shot["frames"])
        x, y, w, h = window
        return self._load(shot["file"]).resize(self.size, Image.LANCZOS, box=(x, y, x + w, y + h))

    def end_frame(self, local):
        W, H = self.size
        end = self.cut["end"]
        canvas = np.empty((H, W, 3), np.float64)
        canvas[:] = self.bg
        cx, cy, r = end_disc(self.cut, local)
        self._paste_disc(canvas, cx, cy, r)
        img = Image.fromarray(np.rint(canvas).astype(np.uint8))
        p = draw_progress(end, local)
        if p > 0:
            wordmark.draw_mark(img, wordmark.layout(self.size, end["unit"]), p, parse_colour(end["colour"]))
        return img

    def _paste_disc(self, canvas, cx, cy, r):
        """Cut the moon out with a circle slightly inside its limb and lay it at (cx, cy) with radius r."""
        src, scx, scy, sr = self.disc
        k = r / sr
        n = int(math.ceil(2 * r)) + 6
        ox, oy = round(cx - n / 2), round(cy - n / 2)
        # source box that maps onto the n x n patch whose top left is (ox, oy); the source is padded with black
        pad = DISC_PAD
        padded = self.disc_padded
        box = (scx + (ox - cx) / k + pad, scy + (oy - cy) / k + pad)
        patch = np.asarray(padded.resize((n, n), Image.LANCZOS, box=(box[0], box[1], box[0] + n / k, box[1] + n / k)),
                           np.float64)
        yy, xx = np.mgrid[0:n, 0:n]
        dist = np.hypot(xx + 0.5 + ox - cx, yy + 0.5 + oy - cy)
        alpha = np.clip((DISC_INSET * r - dist) / EDGE + 0.5, 0.0, 1.0)[..., None]
        H, W = canvas.shape[:2]
        x0, y0, x1, y1 = max(ox, 0), max(oy, 0), min(ox + n, W), min(oy + n, H)
        if x1 <= x0 or y1 <= y0:
            return
        a = alpha[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        p = patch[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        canvas[y0:y1, x0:x1] = a * p + (1 - a) * canvas[y0:y1, x0:x1]

    def add_caption(self, img, frame):
        cap = self.cut.get("caption")
        if not cap:
            return img
        state = caption_state(cap, frame)
        if not state:
            return img
        W, H = self.size
        widths = [self.font.getlength(w) for w in cap["words"]]
        xs = caption_positions(widths, self.font.getlength(" "), W)
        colour = parse_colour(cap["colour"])
        for i, word, alpha in state:
            mask = Image.new("L", self.size, 0)
            ImageDraw.Draw(mask).text((xs[i], cap["y"] * H), word, font=self.font, fill=round(255 * alpha), anchor="lm")
            img.paste(Image.new("RGB", self.size, colour), (0, 0), mask)
        return img

    def frame(self, n):
        part, index, local = locate(self.cut, n)
        img = self.shot_frame(index, local) if part == "shot" else self.end_frame(local)
        return self.add_caption(img, n)


# ---- command line ----

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cut")
    ap.add_argument("--lock", required=True)
    ap.add_argument("--stills", required=True)
    ap.add_argument("--out")
    ap.add_argument("--frame", type=int, action="append")
    ap.add_argument("--frames-out")
    ap.add_argument("--range", help="FIRST-LAST: encode only these film frames, e.g. the closing sequence")
    ap.add_argument("--font")
    ap.add_argument("--font-index", type=int, default=0)
    args = ap.parse_args(argv)
    if bool(args.frame) == bool(args.out):
        ap.error("give either --out (encode) or --frame with --frames-out (single frames)")
    if args.frame and not args.frames_out:
        ap.error("--frame needs --frames-out")
    cut = json.loads(pathlib.Path(args.cut).read_text())
    lock = json.loads(pathlib.Path(args.lock).read_text())
    total = frame_count(cut)
    try:
        check_inputs(cut, lock, args.stills)
        check_font(cut, args.font)
        for n in args.frame or []:
            if not 0 <= n < total:
                raise CutError(f"frame {n} is outside the film (0 to {total - 1})")
        first, last = parse_range(args.range, total)
    except CutError as e:
        ap.error(str(e))
    if args.frame:
        folder = pathlib.Path(args.frames_out)
        targets = [folder / f"frame-{n:05d}.png" for n in args.frame]
    else:
        targets = [pathlib.Path(args.out)]
    for t in targets:
        if t.exists():
            ap.error(f"{t} exists; choose a new name")
    r = Renderer(cut, lock, args.stills, args.font, args.font_index)
    if args.frame:
        targets[0].parent.mkdir(parents=True, exist_ok=True)
        for n, t in zip(args.frame, targets):
            r.frame(n).save(t)
        print(f"{len(targets)} frames written to {folder}")
        return
    out = targets[0]
    out.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(ffmpeg_cmd(r.size, cut["fps"], out), stdin=subprocess.PIPE)
    try:
        for n in range(first, last + 1):
            proc.stdin.write(np.asarray(r.frame(n), np.uint8).tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    if proc.wait() != 0:
        sys.exit("ffmpeg failed")
    count = last - first + 1
    print(f"{count} frames, {count / cut['fps']:.2f} s, {out}")


if __name__ == "__main__":
    main()
