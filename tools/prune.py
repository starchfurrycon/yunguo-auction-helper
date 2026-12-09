# -*- coding: utf-8 -*-
"""按回访结果剔除查无实据的条目"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "yunguo", "bible.json")
R = os.path.join(ROOT, "verify_report.json")
d = json.load(open(P, encoding="utf-8"))
rep = json.load(open(R, encoding="utf-8"))
by_name = {}
for r in rep:
    by_name.setdefault(r["id"], []).append(r)

def status_of(e):
    rs = by_name.get(e.get("name")) or []
    if not rs:
        return "UNKNOWN"
    for r in rs:
        if r.get("url") == e.get("url"):
            return r["status"]
    return rs[0]["status"]

keep, drop = [], []
for e in d:
    st = status_of(e)
    if st in ("MISS", "NOURL"):
        drop.append((e, st))
    else:
        e["verify"] = st
        keep.append(e)

json.dump(keep, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("kept", len(keep), "dropped", len(drop))
from collections import Counter
print("kept by status:", dict(Counter(e.get("verify") for e in keep)))
print("dropped sample:", [x[0]["name"][:16] for x in drop[:10]])
