# -*- coding: utf-8 -*-
"""生成用于自测的模拟星布谷地拍卖界面（构建期使用）"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "C:/Windows/Fonts/msyh.ttc"
W, H = 1280, 720
img = Image.new("RGB", (W, H), (38, 44, 58))
d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, 56], fill=(28, 32, 44))
d.text((20, 18), "星布谷地 · 星空街市 · 梗力收购", font=ImageFont.truetype(FONT, 22), fill=(240, 230, 210))
d.rounded_rectangle([60, 90, 1220, 300], radius=16, fill=(52, 60, 78))
d.text((86, 110), "阿莱：今日收购主题：狂暴的辣味", font=ImageFont.truetype(FONT, 26), fill=(255, 214, 150))
d.text((86, 156), "阿莱想收购：一袋地道的辣椒", font=ImageFont.truetype(FONT, 24), fill=(230, 230, 235))
d.text((86, 200), "你的收购品：一袋晒干的朝天椒", font=ImageFont.truetype(FONT, 24), fill=(200, 230, 255))
d.text((86, 244), "阿莱：你说它辣，凭什么？", font=ImageFont.truetype(FONT, 24), fill=(255, 180, 180))
d.rounded_rectangle([60, 330, 1220, 430], radius=12, fill=(30, 34, 46))
d.text((86, 352), "请输入你的推销发言…", font=ImageFont.truetype(FONT, 22), fill=(120, 128, 140))
img.save(os.path.join(ROOT, "mock.png"))
print("mock ok")
