"""Have a listening model describe a piece of music without being told what it is.
Run from the repository root:
    FAL_BATCH_CAP_USD=0.30 PYTHONPATH=tools python tools/gauges/blind_listen.py <out.json> <label=file> ...

Every piece gets the same question, so that the answers can be compared. Each call is paid for (priced by the
5 seconds of sound) and goes through tools/fal_client.py: priced first, held to the batch cap, written to
costs/cost_log.jsonl. The batch is named by LISTEN_BATCH. The answers file is written again after every
answer, so that an answer already paid for is on disk when a later call fails or the cap stops the run."""
import base64, json, os, pathlib, subprocess, sys
import fal_client

ENDPOINT = "fal-ai/audio-understanding"
BATCH = os.environ.get("LISTEN_BATCH", "L-listen")          # the batch the cost is counted under
PROMPT = ("Listen to this short piece of music and answer plainly, from what you hear only. "
          "1. Genre and style. 2. Every instrument or sound source you can identify, in the order they come in; say which you are "
          "sure of and which you are guessing. 3. Which country or culture does it sound like it comes from, and what in the sound "
          "makes you say so? 4. How is it built over time (what happens when)? 5. Are there vocals or spoken words? "
          "6. Production quality: does it sound like a professionally produced modern pop record? Name anything that sounds "
          "artificial, harsh, muddy, out of tune or out of time. 7. In one sentence: who would this music appeal to?")

out = pathlib.Path(sys.argv[1])
if out.exists():
    raise SystemExit(f"{out} exists")
answers = {}
for arg in sys.argv[2:]:
    label, path = arg.split("=", 1)
    path = pathlib.Path(path)
    seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                                   capture_output=True, text=True, check=True).stdout)
    url = "data:audio/mpeg;base64," + base64.b64encode(path.read_bytes()).decode()
    units = -(-seconds // 5)                                   # priced by the 5 seconds, rounded up
    result = fal_client.run(ENDPOINT, {"audio_url": url, "prompt": PROMPT, "detailed_analysis": True}, units, f"listen:{label}", BATCH)
    answers[label] = result.get("output", result)
    # written after every answer: each one is paid for, and a later call may fail or be stopped by the cap
    out.write_text(json.dumps({"endpoint": ENDPOINT, "prompt": PROMPT, "answers": answers}, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(f"== {label} ({seconds:.1f} s, batch now ${fal_client.batch_spent(BATCH):.2f})\n{answers[label]}\n", flush=True)
