# -*- coding: utf-8 -*-
"""合并子智能体产出的圣经 JSON 到 bible.json（去重、补默认字段）"""
import json, os, sys, glob, unicodedata
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bp = os.path.join(root, "yunguo", "bible.json")
base = json.load(open(bp, encoding="utf-8"))

def key(t):
    t = t or ""
    return "".join(c for c in t if not unicodedata.category(c).startswith("P") and not c.isspace())[:80]

seen = {key(e.get("text", "")): e for e in base}
added = skipped = 0
for pattern in sys.argv[1:]:
    for path in sorted(glob.glob(pattern)):
        try:
            data = json.load(open(path, encoding="utf-8"))
        except Exception as ex:
            print("SKIP", path, ex); continue
        if isinstance(data, dict):
            data = data.get("entries") or data.get("data") or []
        for e in data:
            if not isinstance(e, dict): continue
            t = (e.get("text") or "").strip()
            if len(t) < 5:
                skipped += 1; continue
            k = key(t)
            if k in seen:
                skipped += 1; continue
            e.setdefault("kind", "社区圣经")
            e.setdefault("grade", "原文")
            e.setdefault("tags", [])
            e.setdefault("src", "")
            e.setdefault("url", "")
            e["text"] = t.replace("\\n", "\n")
            seen[k] = e
            added += 1

out = list(seen.values())
json.dump(out, open(bp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("added", added, "skipped", skipped, "total", len(out))
