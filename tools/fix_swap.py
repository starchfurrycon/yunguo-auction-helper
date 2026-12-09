# -*- coding: utf-8 -*-
import json, os
p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "yunguo", "bible.json")
d = json.load(open(p, encoding="utf-8"))
n = 0
for e in d:
    if e.get("name") == "麻辣火锅店":
        e["swap"] = {
            "留下的麻辣火锅店越来越少": "留下的{ITEM}越来越少",
            "这是一家地地道道的麻辣火锅店": "这是一{UNIT}地地道道的{ITEM}"
        }
        n += 1
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("swap fixed", n)
