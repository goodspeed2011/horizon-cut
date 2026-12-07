"""Turn the list of candidate subjects into image prompts, one per picture.

Every picture in the film is framed the same way: the top outline of the subject is one convex arc whose highest
point sits at the centre of the frame, so that a hard cut swaps the thing and keeps the curve. The list
(prompts/candidates-v*.json) says, per subject, what the thing is and which part of it makes the arc; this module
adds the framing and the rules that hold for every picture, so the wording stays the same for all of them.
Lists v1 and v2 drew the arc as a horizon across the whole frame; from v3 it is a moon rising from the bottom edge.

    python tools/prompt_sheet.py prompts/candidates-v1.json --out prompts/candidates-v1.md
"""
import argparse
import json
import pathlib
import re

FRAMING_V1 = (
    "Composition: frame it so close that {arc} becomes one broad, smooth convex arc sweeping across the full "
    "width of the picture, like the horizon of a small planet. The arc runs out of the picture at the left and "
    "right edges; its highest point is at the horizontal centre, at about half the picture height. "
    "Everything below the arc is {below}. Everything above the arc is {above}, calm and uncluttered, so that "
    "the outline stands out cleanly against it.")
LOOK_V1 = "Photorealistic photograph, natural colour, sharp focus on the arc."

# List v2: the v1 pictures came out so close that many could no longer be told apart from any hill or stone.
# The arc rule stays; what makes the subject recognisable must now stay in the picture, and the look is set higher.
FRAMING_V2 = (
    "Composition: {arc} forms one broad, smooth convex arc that runs across the full width of the picture and "
    "leaves it at the left and right edges, like the horizon of a small planet; its highest point is at the "
    "horizontal centre, at about half the picture height. Everything below the arc is {below}. Everything above "
    "the arc is {above}, calm and uncluttered, so that the outline stands out cleanly against it. Frame it only "
    "as close as this needs: the subject must still be recognised at a glance, so keep these in the picture, "
    "clearly visible and in focus: {recognise}.")
LOOK_V2 = (
    "The look of a high-end editorial photograph or a still from a carefully shot feature film: natural light "
    "with soft falloff, rich but restrained colour, deep shadows that keep their detail, and the fine, tactile "
    "texture of the real material. Not glossy, not HDR, not oversaturated, no stock-photo look, no "
    "computer-rendered sheen. Every object, material and setting is accurate to Korea, as a Korean viewer "
    "knows it.")

# List v3: the film became "a moon rises everywhere". The arc is no longer a horizon that runs out at both sides
# but the upper half of a round thing standing in the middle, which leaves room to show what the thing is.
FRAMING_V3 = (
    "Composition: {arc} forms one large, smooth, convex arc in the middle of the picture, like a huge moon rising "
    "from the bottom edge: its highest point is at the horizontal centre, at about half the picture height, and "
    "from there it curves down evenly on both sides until the bottom edge cuts it off, where it is about two "
    "thirds of the picture width across. Inside the arc: {below}. Above and beside the arc: {above}, calm and "
    "uncluttered, so that the outline stands out cleanly against it. The subject must be recognised at a glance, "
    "so keep these in the picture, clearly visible and in focus: {recognise}.")
FRAMINGS = {2: FRAMING_V2, 3: FRAMING_V3}
LATEST = 3
FORMAT = "Wide landscape format, 3:2 or 16:9, at the largest size available."
NO_TEXT = "No text, letters, numbers, logos, signs, captions or watermarks anywhere in the picture."
NO_PEOPLE = "No people."
SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def compose(entry, version=LATEST):
    """The full prompt for one subject, in the wording of list `version`."""
    if version == 1:
        framing, look = FRAMING_V1.format(arc=entry["arc"], below=entry["below"], above=entry["above"]), LOOK_V1
    else:
        framing = FRAMINGS[version].format(arc=entry["arc"], below=entry["below"], above=entry["above"],
                                    recognise=entry["recognise"].strip().rstrip("."))
        look = LOOK_V2
    parts = [entry["subject"].strip(), framing,
             entry.get("light", "").strip(), look, FORMAT, NO_TEXT,
             entry.get("people", NO_PEOPLE).strip()]
    avoid = entry.get("avoid") or []
    if avoid:
        parts.append("Avoid: " + "; ".join(avoid) + ".")
    return " ".join(p for p in parts if p)


def check(data):
    """Raise ValueError when two subjects share an id or an id cannot be used as a file name, or when a v2 list
    leaves out what makes a subject recognisable."""
    seen = set()
    for e in data["subjects"]:
        if data.get("version", 1) >= 2 and not str(e.get("recognise", "")).strip():
            raise ValueError(f"{e['id']}: say what must stay in the picture to recognise it ('recognise')")
        if not SAFE_ID.match(e["id"]):
            raise ValueError(f"id {e['id']!r} cannot be a file name: use a-z, 0-9 and '-' only")
        if e["id"] in seen:
            raise ValueError(f"id {e['id']} is used twice")
        seen.add(e["id"])


def sheet(data):
    """The list as a Markdown page: for each subject its file name, names, kind and prompt."""
    check(data)
    out = [f"# Candidate pictures, list v{data.get('version', 1)}", "",
           "One picture per entry. Save each picture as a PNG under the file name given "
           "(a second try of the same entry: add `-b`, `-c`).", ""]
    for e in data["subjects"]:
        out += [f"## {e['id']}.png", "",
                f"{e['name_ko']} · {e['name_en']} · {e.get('kind', 'still')}", "",
                "```text", compose(e, data.get("version", 1)), "```", ""]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("list", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    args = ap.parse_args(argv)
    args.out.write_text(sheet(json.loads(args.list.read_text(encoding="utf-8"))), encoding="utf-8")
    print(f"{args.out}: written")


if __name__ == "__main__":
    main()
