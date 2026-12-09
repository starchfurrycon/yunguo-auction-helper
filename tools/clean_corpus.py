# -*- coding: utf-8 -*-
"""清洗语料：只保留有取证 URL 的条目（删掉早期手写/转述的 33 条）"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "yunguo", "bible.json")
d = json.load(open(P, encoding="utf-8"))
keep = [e for e in d if e.get("url") and not e.get("id")]
drop = len(d) - len(keep)
json.dump(keep, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("kept", len(keep), "dropped", drop)
