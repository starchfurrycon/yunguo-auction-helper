# -*- coding: utf-8 -*-
"""合成句库：人工校订模板 + 圣经原文里可直接用的短句"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from templates import ITEM, TOPIC, LITERAL
try:
    from templates_ext import ITEM as ITEM2, TOPIC as TOPIC2
    ITEM = ITEM + ITEM2
    TOPIC = TOPIC + TOPIC2
except Exception as _e:
    print("ext skip:", _e)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIBLE = os.path.join(ROOT, "yunguo", "bible.json")
OUT = os.path.join(ROOT, "yunguo", "lines.json")
MAX = 40

def clean(s):
    return re.sub(r"\s+", "", (s or "").strip())

def from_bible():
    rows, seen = [], set()
    try:
        bible = json.load(open(BIBLE, encoding="utf-8"))
    except Exception:
        return rows
    for e in bible:
        for chunk in (e.get("text") or "").split("\n"):
            for s in re.split(r"(?<=[。！？；!?;])", chunk):
                s = clean(s)
                if not (6 <= len(s) <= MAX):
                    continue
                if "{" in s or "}" in s:
                    continue
                k = s
                if k in seen:
                    continue
                seen.add(k)
                rows.append({"t": s, "game": e.get("game", ""), "src": e.get("name", ""),
                             "tags": e.get("tags", [])[:6], "slot": ""})
    return rows

def main():
    rows, seen = [], set()
    for t, g, s in ITEM:
        t = clean(t)
        if len(t.replace("{物品}", "X").replace("{量}", "X")) <= MAX and t not in seen:
            seen.add(t); rows.append({"t": t, "game": g, "src": s, "tags": [], "slot": "物品"})
    for t, g, s in TOPIC:
        t = clean(t)
        if len(t.replace("{话题}", "XXXX")) <= MAX - 2 and t not in seen:
            seen.add(t); rows.append({"t": t, "game": g, "src": s, "tags": [], "slot": "话题"})
    for t in LITERAL:
        t = clean(t)
        if len(t) <= MAX and t not in seen:
            seen.add(t); rows.append({"t": t, "game": "", "src": "", "tags": [], "slot": ""})
    extra = from_bible()
    for r in extra:
        if r["t"] in seen:
            continue
        seen.add(r["t"]); rows.append(r)
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("lines", len(rows), "| 物品空", sum(1 for r in rows if r["slot"] == "物品"),
          "| 话题空", sum(1 for r in rows if r["slot"] == "话题"),
          "| 原文句", sum(1 for r in rows if not r["slot"]))

if __name__ == "__main__":
    main()
