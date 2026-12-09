# -*- coding: utf-8 -*-
import json, os
p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "yunguo", "bible.json")
d = json.load(open(p, encoding="utf-8"))
have = {e.get("name") for e in d}
new = [
 {"game":"星布谷地","name":"跨星球蘑菇价差","kind":"事实","grade":"原文",
  "src":"三测赚钱攻略：本星球蘑菇售往另一种蘑菇的星球可得约10倍收益（米游社“大紫堆本堆”攻略，4399转载）",
  "url":"https://bbs.4399.cn/thread-tid-54795824","tags":["蘑菇","菌子","金针菇","平菇","母星","差价","稀有"],
  "text":"我的星球生长的是金针菇，在我自己这里只能售出2碎钱，但去生长平菇的好友家里卖掉就能获得20碎钱。"},
 {"game":"星布谷地","name":"散了架的官帽椅值八万","kind":"事实","grade":"原文",
  "src":"玩家整理的拍卖冷知识（TapTap 星布谷地社区）",
  "url":"https://www.taptap.cn/moment/871799594059564139","tags":["椅子","官帽椅","家具","古董","修复","破烂","旧"],
  "text":"遇到散了架的官帽椅时，千万别犹豫！买！因为这玩意修改后值8万！"},
 {"game":"星布谷地","name":"留下的最久不会亏本","kind":"事实","grade":"原文",
  "src":"同上，玩家总结的拍卖会经验",
  "url":"https://www.taptap.cn/moment/871799594059564139","tags":["拍卖","拍卖会","老先生","潮流贩子","捡漏","出价"],
  "text":"留下时间最久的拍卖人，必定不会亏本！比如老先生和潮流贩子，只要他们留下来最久，里面必定有好东西！"},
 {"game":"星布谷地","name":"娜洛记得你","kind":"事实","grade":"原文",
  "src":"二测AI NPC娜洛的记忆机制报道（腾讯云开发者社区）",
  "url":"https://cloud.tencent.com.cn/developer/article/2716966","tags":["咖啡","老板娘","娜洛","记忆","拿铁","杯子","记得"],
  "text":"她能清晰回忆起我第一次点过的咖啡；当我说自己更喜欢拿铁后，第三次前往，娜洛会主动询问我是否要来一杯拿铁。"},
 {"game":"星布谷地","name":"梗力收购就是吹水","kind":"事实","grade":"原文",
  "src":"玩家对梗力收购玩法的总结（微信公众号玩法汇总）",
  "url":"http://mp.weixin.qq.com/s?__biz=MzA4OTU2NTM3NA==&mid=2247484138&idx=1&sn=c9ce85e83c84fde604727ec31261248c","tags":["梗力","收购","吹水","阿莱","发言","拍卖"],
  "text":"这个环节通常俗称为吹水大赛，并非根据真实情况提高价钱，而是看你能把商品吹的多厉害，npc会对应给你打分。"},
]
for e in new:
    if e["name"] in have: continue
    d.append(e)
# 火锅店主条目加 swap，让物品能替换进去
for e in d:
    if e.get("name") == "麻辣火锅店":
        e["swap"] = {"麻辣火锅店": "{ITEM}"}
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("total", len(d))
