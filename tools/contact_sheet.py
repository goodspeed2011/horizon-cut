"""One picture that shows every shot of a finished film: a frame from the middle of each shot, in order,
and the last frame of the closing sequence.

    python tools/contact_sheet.py renders/cut-v2.mp4 edits/cut-v2.json --out docs/contact-sheet-v2.jpg

The frames are read from the film itself, so the sheet shows what was rendered, not what was planned.
An existing file is not overwritten.
"""
import argparse
import json
import pathlib
import sys

from PIL import Image

from frames import iter_frames


def picks(cut):
    """The film frame shown for each shot (its middle frame), then the last frame of the closing sequence."""
    out, start = [], 0
    for shot in cut["shots"]:
        out.append(start + shot["frames"] // 2)
        start += shot["frames"]
    if cut.get("end"):
        out.append(start + cut["end"]["frames"] - 1)
    return out


def build(film, cut, columns, tile_w, background=(0, 0, 0)):
    wanted = picks(cut)
    found = {}
    for n, frame in enumerate(iter_frames(film)):
        if n in wanted:
            found[n] = Image.fromarray(frame)
        if n >= wanted[-1]:
            break
    missing = [n for n in wanted if n not in found]
    if missing:
        sys.exit(f"the film ends before frame {missing[0]}; it does not match the edit list")
    first = found[wanted[0]]
    tile_h = round(tile_w * first.height / first.width)
    rows = -(-len(wanted) // columns)
    sheet = Image.new("RGB", (columns * tile_w, rows * tile_h), background)
    for i, n in enumerate(wanted):
        sheet.paste(found[n].resize((tile_w, tile_h), Image.LANCZOS), ((i % columns) * tile_w, (i // columns) * tile_h))
    return sheet


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("film")
    ap.add_argument("cut", help="the edit list the film was made from")
    ap.add_argument("--out", required=True)
    ap.add_argument("--columns", type=int, default=6)
    ap.add_argument("--tile-width", type=int, default=320)
    args = ap.parse_args(argv)
    out = pathlib.Path(args.out)
    if out.exists():
        sys.exit(f"{out} exists; nothing was written")
    cut = json.loads(pathlib.Path(args.cut).read_text(encoding="utf-8"))
    background = tuple(int(cut.get("background", "#000000")[i:i + 2], 16) for i in (1, 3, 5))
    sheet = build(args.film, cut, args.columns, args.tile_width, background)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=88) if out.suffix.lower() in (".jpg", ".jpeg") else sheet.save(out)
    print(f"{out}: {len(picks(cut))} tiles, {sheet.width} x {sheet.height}")


if __name__ == "__main__":
    main()
