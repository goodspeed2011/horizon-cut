"""Read frames out of a video file with ffmpeg, without writing anything."""
import json
import subprocess
from fractions import Fraction

import numpy as np


def probe(path):
    """Width, height and frame rate of the first video stream."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate", "-of", "json", str(path)],
        stdout=subprocess.PIPE, check=True).stdout
    st = json.loads(out)["streams"][0]
    return {"width": int(st["width"]), "height": int(st["height"]), "fps": float(Fraction(st["r_frame_rate"]))}


def iter_raw_frames(stream, width, height):
    """Yield H x W x 3 uint8 frames from a stream of packed rgb24 bytes. An incomplete last frame is dropped."""
    size = width * height * 3
    while True:
        buf = stream.read(size)
        if len(buf) < size:
            return
        yield np.frombuffer(buf, np.uint8).reshape(height, width, 3)


def iter_frames(path, width=None):
    """Yield every stored frame of a video once, as H x W x 3 uint8, optionally scaled down to `width`
    (area-averaged). Frames are passed through as stored: none is repeated or dropped to fill out the timing,
    so a gap in the time stamps does not change the count."""
    info = probe(path)
    w, h = info["width"], info["height"]
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(path)]
    if width and width < w:
        h = max(2, round(h * width / w / 2) * 2)
        w = width
        cmd += ["-vf", f"scale={w}:{h}:flags=area"]
    cmd += ["-an", "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    try:
        yield from iter_raw_frames(proc.stdout, w, h)
    finally:
        if proc.poll() is None:          # the caller stopped early: end ffmpeg before it complains about the pipe
            proc.kill()
        proc.stdout.close()
        proc.wait()


def scenes_to_cuts(scenes, fps):
    """Turn the scene list of a PostLumina `scenes` analysis (start/end in seconds) into cut frame numbers."""
    return [round(s["start"] * fps) for s in scenes[1:]]
