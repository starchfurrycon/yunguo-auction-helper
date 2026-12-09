# -*- coding: utf-8 -*-
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIB = os.path.join(ROOT, "yunguo", "bible.json")
WORK = os.path.dirname(ROOT)
cur = json.load(open(BIB, encoding="utf-8"))
dropped = json.load(open(os.path.join(WORK, "dropped.json"), encoding="utf-8"))
idx = {}
for e in dropped:
    idx[(e.get("name"), e.get("game"))] = e

added_fix = added_new = 0
for f in ("fix-a.json", "fix-b.json"):
    p = os.path.join(WORK, "inbox", f)
    if not os.path.exists(p):
        continue
    for r in json.load(open(p, encoding="utf-8")):
        if not r.get("ok"):
            continue
        e = idx.get((r.get("name"), r.get("game")))
        if not e:
            continue
        e["url"] = r.get("url") or e.get("url")
        if r.get("src"):
            e["src"] = r["src"]
        e["verify"] = "PENDING"
        cur.append(e)
        added_fix += 1

def key(t):
    return "".join(c for c in (t or "") if c.isalnum())[:80]
seen = {key(e.get("text")) for e in cur}
for f in ("new-a.json", "new-b.json"):
    p = os.path.join(WORK, "inbox", f)
    if not os.path.exists(p):
        continue
    for e in json.load(open(p, encoding="utf-8")):
        t = (e.get("text") or "").strip()
        if len(t) < 4 or key(t) in seen:
            continue
        e.setdefault("kind", "社区圣经")
        e.setdefault("grade", "原文")
        e.setdefault("tags", [])
        e.setdefault("src", "")
        e["text"] = t.replace("\\n", "\n")
        e["verify"] = "PENDING"
        seen.add(key(t))
        cur.append(e)
        added_new += 1

json.dump(cur, open(BIB, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("restored", added_fix, "new", added_new, "total", len(cur))
