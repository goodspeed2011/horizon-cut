"""One picture that shows every shot of a finished film: a frame from the middle of each shot, in order,
and the last frame of the closing sequence.

    python tools/contact_sheet.py renders/cut-v2.mp4 edits/cut-v2.json --out docs/contact-sheet-v2.jpg

The frames are read from the film itself, so the sheet shows what was rendered, not what was planned.
An existing file is not overwritten.

    python tools/contact_sheet.py renders/cut-v3.mp4 edits/cut-v3.json --out strips.png --columns 2 --strip 120

With --strip, each tile is the band of the frame round the line of the edit list, at full size, with the line
marked at both ends. An arc that sits a few pixels off the line shows here, and so does lettering that stands
in front of something as light as itself.

With --ends, the first and the last frame of every shot are shown in place of its middle frame. A video model
often moves in slowly on its subject, and the arc then creeps by a fraction of a pixel a frame: the middle
frame can sit on the line while the last one does not.
"""
import argparse
import json
import pathlib
import sys

from PIL import Image

from frames import iter_frames

MARK = (255, 255, 0)        # the colour of the marks that show the line on a strip


def picks(cut, ends=False):
    """The film frame shown for each shot (its middle frame; with `ends`, its first and its last frame), then
    the last frame of the closing sequence."""
    out, start = [], 0
    for shot in cut["shots"]:
        out += [start, start + shot["frames"] - 1] if ends else [start + shot["frames"] // 2]
        start += shot["frames"]
    if cut.get("end"):
        out.append(start + cut["end"]["frames"] - 1)
    return out


def strip_box(size, line, centre, width, height):
    """The band of the frame round the line, as (left, top, right, bottom) in pixels."""
    W, H = size
    width, height = min(width, W), min(height, H)
    left = min(max(round(centre * W - width / 2), 0), W - width)
    top = min(max(round(line * H - height / 2), 0), H - height)
    return left, top, left + width, top + height


def strip(frame, cut, width, height):
    """The band of one frame round the line, with the line marked at its two ends."""
    line = cut.get("line", 0.5)
    box = strip_box(frame.size, line, cut.get("centre", 0.5), width, height)
    tile = frame.crop(box)
    y, mark = round(line * frame.height) - box[1], max(1, tile.width // 20)
    for x in list(range(mark)) + list(range(tile.width - mark, tile.width)):
        tile.putpixel((x, y), MARK)
    return tile


def build(film, cut, columns, tile_w, background=(0, 0, 0), strip_h=None, strip_w=800, ends=False):
    wanted = picks(cut, ends)
    found = {}
    for n, frame in enumerate(iter_frames(film)):
        if n in wanted:
            found[n] = Image.fromarray(frame)
        if n >= wanted[-1]:
            break
    missing = [n for n in wanted if n not in found]
    if missing:
        sys.exit(f"the film ends before frame {missing[0]}; it does not match the edit list")
    if strip_h:
        tiles = [strip(found[n], cut, strip_w, strip_h) for n in wanted]
    else:
        first = found[wanted[0]]
        size = (tile_w, round(tile_w * first.height / first.width))
        tiles = [found[n].resize(size, Image.LANCZOS) for n in wanted]
    tile_w, tile_h = tiles[0].size
    rows = -(-len(wanted) // columns)
    sheet = Image.new("RGB", (columns * tile_w, rows * tile_h), background)
    for i, tile in enumerate(tiles):
        sheet.paste(tile, ((i % columns) * tile_w, (i // columns) * tile_h))
    return sheet


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("film")
    ap.add_argument("cut", help="the edit list the film was made from")
    ap.add_argument("--out", required=True)
    ap.add_argument("--columns", type=int, default=6)
    ap.add_argument("--tile-width", type=int, default=320)
    ap.add_argument("--strip", type=int, metavar="HEIGHT", help="show the band round the line at full size, this many pixels high")
    ap.add_argument("--strip-width", type=int, default=800)
    ap.add_argument("--ends", action="store_true", help="show the first and the last frame of every shot, not its middle frame")
    args = ap.parse_args(argv)
    out = pathlib.Path(args.out)
    if out.exists():
        sys.exit(f"{out} exists; nothing was written")
    cut = json.loads(pathlib.Path(args.cut).read_text(encoding="utf-8"))
    background = tuple(int(cut.get("background", "#000000")[i:i + 2], 16) for i in (1, 3, 5))
    sheet = build(args.film, cut, args.columns, args.tile_width, background, args.strip, args.strip_width, args.ends)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=88) if out.suffix.lower() in (".jpg", ".jpeg") else sheet.save(out)
    print(f"{out}: {len(picks(cut, args.ends))} tiles, {sheet.width} x {sheet.height}")


if __name__ == "__main__":
    main()
