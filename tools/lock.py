"""Lock a picture to the line: the crop that puts the top of its arc where every shot has it.

Only scale and translation are used, never rotation or warping, so the picture keeps its shape. The crop has
the shape of the output frame; scaled to the output size, the top of the arc lands on (centre, line).
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Crop:
    x: int
    y: int
    w: int
    h: int

    def zoom(self, out_w=1920):
        """How much the crop is enlarged to fill the output (above 1 the picture is scaled up)."""
        return out_w / self.w


def lock_crop(arc_x, arc_y, src_w, src_h, out_w=1920, out_h=1080, line=0.5, centre=0.5, zoom=None):
    """Crop rectangle in source pixels.

    arc_x, arc_y: the top of the arc, in pixel-centre coordinates of the source (as arc.find_arc gives it).
    line, centre: where it has to land, as shares of the output height and width.
    zoom: output width / crop width. Left out, the largest crop that fits inside the picture is used.
    """
    px, py = arc_x + 0.5, arc_y + 0.5                       # distance from the left and top edges
    shape = out_w / out_h
    widest = min(px / centre, (src_w - px) / (1.0 - centre),
                 py / line * shape, (src_h - py) / (1.0 - line) * shape)
    if zoom is None:
        w = widest
    else:
        w = out_w / zoom
        if w > widest + 1e-6:
            raise ValueError(f"zoom {zoom} needs a crop {w:.0f} px wide; this picture allows {widest:.0f} px "
                             f"(zoom {out_w / widest:.3f} or more)")
    w = int(w // 2) * 2
    h = int(round(w / shape / 2)) * 2
    x = min(max(int(round(px - centre * w)), 0), src_w - w)
    y = min(max(int(round(py - line * h)), 0), src_h - h)
    return Crop(x, y, w, h)
