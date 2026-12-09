# -*- coding: utf-8 -*-
import json, io, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
entries = json.load(open(os.path.join(root, "yunguo", "bible.json"), encoding="utf-8"))
kuang = {
 "麻辣仙人": "麻辣鲜人", "插友": "茶友", "酷狗": "酷苟", "库叠": "库跌",
 "归批": "归皮", "混厕": "混测", "米桑": "米叁", "米孝子": "米校子",
 "原批": "原皮", "丫丁": "鹰脚", "kg": "K9", "粥批": "粥友", "舟批": "舟友",
 "潮批": "潮友", "崩批": "崩友", "双批": "双宝", "米卫兵": "米门", "op": "原皮"
}
ban = ["原批", "米桑", "米孝子", "米卫兵", "鸡场", "混厕", "有男不玩", "粥批", "舟批",
       "潮批", "崩批", "双批", "归批", "插友", "酷狗"]
data = {"entries": entries, "kuang": kuang, "ban": ban}
src = io.open(os.path.join(root, "yunguo", "app.py"), encoding="utf-8").read()
lit = json.dumps(data, ensure_ascii=False)
assert "DATA = __DATA__" in src, "placeholder missing"
out = src.replace("DATA = __DATA__", "DATA = json.loads(r'''" + lit + "''')")

# 图标：64px PNG -> base64，运行时无外部文件
try:
    from PIL import Image
    import base64, io as _io
    im = Image.open(os.path.join(root, "assets", "yunguo.png")).convert("RGBA")
    im.thumbnail((64, 64), Image.LANCZOS)
    b = _io.BytesIO(); im.save(b, format="PNG")
    icon = base64.b64encode(b.getvalue()).decode()
    out = out.replace('ICON_B64 = "__ICON__"', 'ICON_B64 = "' + icon + '"')
except Exception as ex:
    print("icon skip:", ex)
io.open(os.path.join(root, "yunguo", "app_build.py"), "w", encoding="utf-8").write(out)
print("embedded", len(out), "entries", len(entries))
