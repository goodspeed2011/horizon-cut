"""Write edits/cut-v5.json: the 38 shots on a beat of 16 frames, with holds and runs. Scratch helper.
Run from the repository root:
    python history/builders/build_cut_v5.py [--write]

It reads edits/cut-v4.json, the finished version 4 (renders/cut-v4.mp4, for the colour of each shot) and the clips
in media/video-raw, and two small lists kept beside this script: v5-new-clips.json (the second takes and their
first frames) and v5-dark.json (the places whose lettering is dark). The colours are kept between runs in
v4-colours-by-id.json, in the folder named by GAUGE_SCRATCH (the system's temporary folder if it is not set).
Without --write it only prints the plan."""
import json, os, pathlib, subprocess, sys, tempfile
sys.path.insert(0, "tools")
import cut_contrast as cc

HERE = pathlib.Path(__file__).resolve().parent
S = pathlib.Path(os.environ.get("GAUGE_SCRATCH") or tempfile.gettempdir())

BEAT = 16
v4 = json.loads(pathlib.Path("edits/cut-v4.json").read_text(encoding="utf-8"))
by = {s["id"]: s for s in v4["shots"]}
plan = [("h01-daereungwon-dawn", 4), ("h02-dalhangari", 2), ("h03-wafer", 2),
        ("h04-janggu", 1), ("h07-kimjang", 1), ("h34-archery-b", 1), ("h25-bingsu", 1), ("h22-rain-umbrella", 1), ("h35-makgeolli", 1),
        ("h39-dol-hareubang", .5), ("h10-ramyeon", .5), ("h28-gamasot-b", .5), ("h17-onggi-rain", .5),
        ("h14-hojakdo", 2),
        ("h05-celadon", 1), ("h38-mugunghwa", 1), ("h09-buchaechum", 1), ("h13-tea-field", 2),
        ("h08-propeller", 1), ("h21-gat", 1), ("h06-oled-wave", 1),
        ("h30-gochu", .5), ("h40-han-bridge", .5), ("h33-rocket", .5), ("h15-najeon", .5), ("h29-choga-snow", .5), ("h26-bangjja-b", .5), ("h20-ddp-b", .5), ("h37-salt-farm", .5),
        ("h18-samgyeopsal", .25), ("h27-hapjukseon", .25), ("h12-car-body", .25), ("h23-oreum-b", .25), ("h16-lightstick", .25), ("h36-tteokbokki", .25),
        ("h41-irworobongdo-c", .25), ("h32-jwibulnori", .25),
        ("h44-daereungwon-night", 7)]
ids = [p[0] for p in plan]
lengths = [int(round(p[1] * BEAT)) for p in plan]
assert len(ids) == 38 and len(set(ids)) == 38 and sum(lengths) == 39 * BEAT, (len(ids), sum(lengths))
keep = [0, 1, 2, 3, 13, 17, 35, 36, 37]

# colours of the graded shots, read from the finished version 4
store = S / "v4-colours-by-id.json"
if store.exists():
    col = json.loads(store.read_text())
else:
    c = cc.shot_colours("renders/cut-v4.mp4", v4["shots"])
    col = {s["id"]: [float(x) for x in v] for s, v in zip(v4["shots"], c)}
    store.write_text(json.dumps(col))
colours = [col[i] for i in ids]
kinds = [cc.kinds_of(by[i]) for i in ids]
order = cc.arrange(colours, lengths, keep=keep, enough=45.0, rounds=40000, seed=3, stretch=0, kinds=kinds, alike=25.0)
final = [ids[o] for o in order]
cc.report("as planned", colours)
cc.report("arranged  ", [colours[o] for o in order])
print("neighbours of one kind:", sum(1 for a, b in zip(order, order[1:]) if kinds[a] & kinds[b]))

# new clips and their runs of frames; every other shot keeps the middle of the run it had
new = {"h01-daereungwon-dawn": ("h01-daereungwon-dawn-veo-lite-b.mp4", 30),
       "h03-wafer": ("h03-wafer-veo-lite-c.mp4", 28, "no crop"),
       "h08-propeller": ("h08-propeller-veo-lite-b.mp4", 8),
       "h13-tea-field": ("h13-tea-field-veo-lite-b.mp4", 22)}
new.update(json.loads((HERE / "v5-new-clips.json").read_text())
           if (HERE / "v5-new-clips.json").exists() else {})
pushes = {"h01-daereungwon-dawn": {"per_second": 0.03}, "h02-dalhangari": {"per_second": 0.05}, "h03-wafer": {"per_second": 0.04, "x": 0.456},
          "h14-hojakdo": {"per_second": 0.08, "x": 0.25}, "h05-celadon": {"per_second": 0.06},
          "h44-daereungwon-night": {"per_second": 0.02, "x": 0.496}}

def count(clip):
    return int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                               "stream=nb_read_packets", "-of", "csv=p=0", "media/video-raw/" + clip], capture_output=True, text=True).stdout.strip())

shots = []
for place, i in enumerate(final):
    s = json.loads(json.dumps(by[i])); n = lengths[place]
    if i in new:
        s["clip"], s["from"] = new[i][0], new[i][1]
        if len(new[i]) > 2: s.pop("crop", None)          # a new take is read afresh: the old crop was for the old take
    elif i not in ("h44-daereungwon-night",):
        s["from"] = s["from"] + (s["frames"] - n) // 2
    s["frames"] = n
    total = count(s["clip"])
    s["from"] = max(0, min(s["from"], total - n))
    assert s["from"] + n <= total, (i, s["from"], n, total)
    s.pop("push", None)
    if i in pushes: s["push"] = pushes[i]
    shots.append(s)

starts = [sum(lengths[:k]) for k in range(38)]
at = lambda beat: int(round(beat * BEAT))
lt = json.loads(json.dumps(v4["lettering"]))
for w, (a, b) in zip(lt["words"], ((18, 23), (23, 26), (26, 32))):
    w["from"], w["to"] = at(a), at(b) - 1
T = at(32)
lt["titles"][0].update({"from": T + 5, "to": T + 44}); lt["titles"][1].update({"from": T + 5, "to": T + 44})
lt["titles"][2].update({"from": at(35), "to": at(35) + 46, "move": [at(36), at(35) + 46]})
lt["dark_shots"] = json.loads((HERE / "v5-dark.json").read_text()) \
    if (HERE / "v5-dark.json").exists() else []
out = {"version": 5, "fps": v4["fps"], "size": v4["size"], "line": v4["line"], "centre": v4["centre"],
       "beat": {"frames": BEAT, "first": 0},
       "note": "Version 5. The film has a beat, 16 frames long (93.75 a minute at 25 frames a second), and is 39 beats long. Every cut is on a beat, a half beat or a quarter. The pace changes: the opening shots are held for four and two beats, the middle goes a beat a shot with one run at twice that speed, two shots are held for two beats (the tiger painting, with a push toward its eyes, and the tea field), and the film runs into the title at a half beat and then a quarter beat a shot. Version 4 went at one pace throughout, and the maker found every shot flashing by. Six shots have new clips with one large movement (prompts/motion-v2.json). Within the places of one length the order was chosen for large jumps of colour and lightness (tools/cut_contrast.py).",
       "shots": shots, "lettering": lt, "loop": v4["loop"]}
for k, s in enumerate(shots):
    print(f"{k:2d} beat {starts[k] / BEAT:5.2f} {s['frames']:3d} fr  {s['id']:24s} {s['clip'][-22:]:22s} from {s['from']:3d}" + ("  push" if s.get("push") else ""))
if "--write" in sys.argv:
    pathlib.Path("edits/cut-v5.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("written")
