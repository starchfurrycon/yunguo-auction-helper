# -*- coding: utf-8 -*-
import json, os
p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "yunguo", "bible.json")
d = json.load(open(p, encoding="utf-8"))
n = 0
for e in d:
    if not e.get("grade"):
        e["grade"] = "原文"; n += 1
    e.setdefault("tags", [])
    if not e.get("src"): e["src"] = ""
    if not e.get("url"): e["url"] = ""
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("backfilled", n, "total", len(d))
