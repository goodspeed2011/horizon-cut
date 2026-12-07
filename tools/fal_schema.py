#!/usr/bin/env python3
"""Print the input parameters of fal endpoints from their public OpenAPI schema. No key needed.

usage: python3 tools/fal_schema.py <endpoint_id> [...]
e.g.   python3 tools/fal_schema.py bytedance/seedance-2.0/mini/image-to-video
"""
import json, sys, urllib.parse, urllib.request

for ep in sys.argv[1:]:
    print("===", ep)
    url = "https://fal.ai/api/openapi/queue/openapi.json?endpoint_id=" + urllib.parse.quote(ep, safe="")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json"}), timeout=30) as r:
            d = json.loads(r.read().decode())
    except Exception as e:
        print("  ERR", str(e)[:200])
        continue
    for name, s in d.get("components", {}).get("schemas", {}).items():
        if not name.lower().endswith("input"):
            continue
        for k, v in (s.get("properties") or {}).items():
            desc = (v.get("description") or "")[:140].replace("\n", " ")
            enum = v.get("enum")
            if enum is None and v.get("anyOf"):
                enum = [a.get("enum") or a.get("type") or a.get("$ref") for a in v["anyOf"]]
            print("  %s: default=%r enum=%s min=%s max=%s | %s" % (
                k, v.get("default"), enum, v.get("minimum"), v.get("maximum"), desc))
