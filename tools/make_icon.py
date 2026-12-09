# -*- coding: utf-8 -*-
"""由官方云果Q版头像生成应用图标（构建期使用）"""
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "assets", "avatar.png")
OUT = os.path.join(ROOT, "assets")

im = Image.open(ART).convert("RGBA")
w, h = im.size
side = max(w, h)
# 方形画布 + 轻微留白，保持原图比例，不裁切
pad = int(side * 0.06)
canvas = Image.new("RGBA", (side + pad * 2, side + pad * 2), (0, 0, 0, 0))
canvas.paste(im, ((canvas.width - w) // 2, (canvas.height - h) // 2), im)
big = canvas.resize((512, 512), Image.LANCZOS)
big.save(os.path.join(OUT, "yunguo.png"))
canvas.resize((256, 256), Image.LANCZOS).save(
    os.path.join(OUT, "yunguo.ico"),
    sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("icon ok", big.size)
