# -*- coding: utf-8 -*-
"""生成云果图标（构建期使用，不随程序运行）"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
os.makedirs(OUT, exist_ok=True)

S = 1024
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([40, 40, S-40, S-40], radius=220, fill=(255, 238, 220, 255))
d.rounded_rectangle([40, 40, S-40, S-40], radius=220, outline=(214, 120, 72, 255), width=18)
d.ellipse([150, 150, 390, 390], fill=(196, 96, 58, 255))
d.ellipse([195, 195, 345, 345], fill=(255, 236, 226, 255))
d.ellipse([634, 150, 874, 390], fill=(196, 96, 58, 255))
d.ellipse([679, 195, 829, 345], fill=(255, 236, 226, 255))
d.ellipse([190, 220, 834, 864], fill=(232, 124, 74, 255))
d.ellipse([300, 430, 724, 830], fill=(255, 232, 214, 255))
d.ellipse([300, 470, 470, 660], fill=(120, 58, 42, 255))
d.ellipse([554, 470, 724, 660], fill=(120, 58, 42, 255))
d.ellipse([360, 530, 420, 600], fill=(255, 255, 255, 255))
d.ellipse([380, 552, 410, 596], fill=(40, 30, 28, 255))
d.ellipse([614, 530, 674, 600], fill=(255, 255, 255, 255))
d.ellipse([634, 552, 664, 596], fill=(40, 30, 28, 255))
d.ellipse([470, 650, 554, 712], fill=(78, 44, 36, 255))
d.arc([440, 690, 584, 780], start=20, end=160, fill=(120, 58, 42, 255), width=14)
d.arc([420, 300, 520, 400], start=200, end=340, fill=(255, 240, 225, 255), width=20)
d.arc([504, 300, 604, 400], start=200, end=340, fill=(255, 240, 225, 255), width=20)
d.ellipse([470, 110, 560, 210], fill=(112, 178, 92, 255))
d.line([515, 180, 515, 250], fill=(84, 140, 70, 255), width=16)
d.ellipse([250, 660, 340, 730], fill=(255, 170, 150, 160))
d.ellipse([684, 660, 774, 730], fill=(255, 170, 150, 160))
img.save(os.path.join(OUT, "yunguo.png"))
img.resize((256, 256), Image.LANCZOS).save(
    os.path.join(OUT, "yunguo.ico"),
    sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("icon ok")
