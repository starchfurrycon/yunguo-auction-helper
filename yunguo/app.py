# -*- coding: utf-8 -*-
"""云果拍卖助手 — 星布谷地「梗力收购」圣经句库
物品 + 话题 -> 从带空圣经短句里随机取一句、把词填进去 -> 进剪贴板 -> 粘贴后自动换下一句，可无限生成直到点停。
不截图、不识别、不联网、不写盘。
"""
import re, sys, json, time, random, queue, ctypes, argparse
from ctypes import wintypes

APP, VER = "云果拍卖助手", "3.0.0"
DATA = __DATA__
LINES = DATA["lines"]
KUANG = DATA["kuang"]
BAN = DATA["ban"]

user32 = ctypes.WinDLL("user32", use_last_error=True)
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try: user32.SetProcessDPIAware()
    except Exception: pass

# ---------------- 剪贴板 ----------------
k32 = ctypes.windll.kernel32
k32.GlobalAlloc.restype = ctypes.c_void_p
k32.GlobalLock.restype = ctypes.c_void_p
k32.GlobalLock.argtypes = [ctypes.c_void_p]
k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.GetClipboardData.restype = ctypes.c_void_p
user32.GetClipboardData.argtypes = [wintypes.UINT]
user32.SetClipboardData.restype = ctypes.c_void_p
user32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]

def get_clip():
    if not user32.OpenClipboard(None):
        return ""
    try:
        h = user32.GetClipboardData(13)
        if not h:
            return ""
        p = k32.GlobalLock(ctypes.c_void_p(h))
        try:
            return ctypes.wstring_at(p)
        finally:
            k32.GlobalUnlock(ctypes.c_void_p(h))
    finally:
        user32.CloseClipboard()

def _set_clip_once(text):
    for _ in range(8):
        if user32.OpenClipboard(None):
            break
        time.sleep(0.03)
    else:
        return False
    try:
        user32.EmptyClipboard()
        buf = ctypes.create_unicode_buffer(text)
        h = k32.GlobalAlloc(0x0002, ctypes.sizeof(buf))
        p = k32.GlobalLock(ctypes.c_void_p(h))
        ctypes.memmove(p, buf, ctypes.sizeof(buf))
        k32.GlobalUnlock(ctypes.c_void_p(h))
        user32.SetClipboardData(13, ctypes.c_void_p(h))
    finally:
        user32.CloseClipboard()
    return True

def set_clip(text):
    for _ in range(3):
        _set_clip_once(text)
        time.sleep(0.02)
        if get_clip() == text:
            return True
    return False

# ---------------- 语料处理 ----------------
MAX_CHARS = 40
MEASURE = "个只把条张本块根袋瓶碗盏颗枚件双匹口朵粒片串盒箱包台部辆架支面罐"

GAME_MASK = {
    "崩坏3": "那家的老游戏", "崩坏三": "那家的老游戏", "崩坏：星穹铁道": "那家的太空那款",
    "星穹铁道": "那家的太空那款", "绝区零": "那家的动作那款", "原神": "那款开放世界",
    "未定事件簿": "那家的乙女", "明日方舟": "那家的塔防", "少女前线2：追放": "那家的枪娘续作",
    "少女前线": "那家的枪娘", "碧蓝航线": "那家的舰娘", "蔚蓝档案": "那家的学园",
    "公主连结": "那家的公会", "阴阳师": "那家的和风", "鸣潮": "隔壁那款",
    "战双帕弥什": "隔壁那款动作", "尘白禁区": "那家火锅店", "归龙潮": "要跑的那家",
    "幻塔": "那家的废土", "深空之眼": "那家的星海", "重返未来1999": "那家的雨",
    "无期迷途": "那家的局子", "白荆回廊": "那家的走廊", "千年之旅": "那家的千年",
    "双生视界": "那家的咖啡", "白夜极光": "那家的光", "王者荣耀": "那家的MOBA",
    "库洛游戏": "隔壁厂商", "鹰角网络": "那家做塔防的", "叠纸": "那家做乙女的",
}
CONTACT = re.compile(r"(个?[qQ]{2}|威信|微信|vx|VX|v信|企鹅|群号|加群|私聊|代肝|代练)")

UNIT_MAP = [("龙","只"),("虾","只"),("蟹","只"),("鱼","条"),("贝","只"),("椒","袋"),
            ("种子","粒"),("麦","把"),("花","朵"),("菇","朵"),("菌","朵"),("茶","罐"),
            ("咖啡","杯"),("汤","碗"),("酒","瓶"),("书","本"),("纸","张"),("票","张"),
            ("椅","把"),("凳","把"),("刀","把"),("伞","把"),("钟","个"),("表","块"),
            ("玩偶","个"),("立牌","个"),("徽章","枚"),("药","份"),("衣","件"),
            ("鞋","双"),("锅","口"),("灯","盏"),("星","颗"),("糖","颗"),("果","颗"),
            ("肉","块"),("饼","张"),("面","把"),("米","袋"),("笔","支"),("扇","把"),
            ("石","块"),("矿","块"),("木","根"),("家具","件"),("瓜","个")]

def unit_of(item):
    for k, u in UNIT_MAP:
        if k in item:
            return u
    return "个"

def clean_item(s):
    s = (s or "").strip()
    s = re.sub(r"^[一两二三四五六七八九十几0-9]+\s*[" + MEASURE + r"]\s*的?", "", s)
    s = re.sub(r"^(这|那)[个只条张本把袋瓶碗块根](的)?", "", s)
    return s.strip() or "东西"

def sanitize(s):
    for bad in BAN:
        s = s.replace(bad, "那家")
    for k, v in KUANG.items():
        s = s.replace(k, v)
    for k, v in GAME_MASK.items():
        s = s.replace(k, v)
    if CONTACT.search(s):
        s = CONTACT.sub("那事", s)
    return s

def split_len(s, limit=MAX_CHARS):
    s = s.strip()
    if len(s) <= limit:
        return [s] if s else []
    parts, cur = [], ""
    for seg in re.split(r"(?<=[，、,；;：:])", s):
        if len(cur) + len(seg) <= limit:
            cur += seg
        else:
            if cur:
                parts.append(cur)
            cur = seg
    if cur:
        parts.append(cur)
    return [x.strip().rstrip("，、；：,;:") for x in parts if x.strip()]

# ---------------- 句库随机袋 ----------------
ITEM_TPL = [x for x in LINES if x.get("slot") == "物品"]
TOPIC_TPL = [x for x in LINES if x.get("slot") == "话题"]
FREE_TPL = [x for x in LINES if not x.get("slot")]

class Bag:
    def __init__(self, items):
        self.items = items
        self.pool = []
    def draw(self):
        if not self.items:
            return None
        if not self.pool:
            self.pool = self.items[:]
            random.shuffle(self.pool)
        return self.pool.pop()

BAG_ITEM, BAG_TOPIC, BAG_FREE = Bag(ITEM_TPL), Bag(TOPIC_TPL), Bag(FREE_TPL)

def draw_line(item, topic, unit, want_topic=None):
    """抽一条模板并填词；返回 (文本, 记录)"""
    use_topic = (want_topic if want_topic is not None
                 else (bool(topic) and random.random() < 0.38))
    if use_topic and topic:
        r = BAG_TOPIC.draw()
        if r:
            t = r["t"].replace("{话题}", topic)
            t = sanitize(t)
            if 4 <= len(t) <= MAX_CHARS:
                return t, r
    r = BAG_ITEM.draw()
    if r:
        t = r["t"].replace("{物品}", item).replace("{量}", unit)
        t = sanitize(t)
        if 4 <= len(t) <= MAX_CHARS:
            return t, r
    r = BAG_FREE.draw()
    if r:
        t = sanitize(r["t"])
        if 4 <= len(t) <= MAX_CHARS:
            return t, r
    return "", {}

def make_one(item_raw, topic_raw, join=False):
    item = clean_item(item_raw)
    topic = (topic_raw or "").strip()
    unit = unit_of(item)
    line, rec = draw_line(item, topic, unit)
    if not line:
        return "", {}
    if join:
        line2, rec2 = draw_line(item, topic, unit, want_topic=False)
        if line2 and len(line) + 1 + len(line2) <= MAX_CHARS:
            line = line + "，" + line2
    return line, rec

# ---------------- 界面 ----------------
import ttkbootstrap as tb
from ttkbootstrap.constants import *
import tkinter as tk

THEME = "cosmo"
ICON_B64 = "__ICON__"
VK_CONTROL, VK_V, VK_INSERT, VK_MENU = 0x11, 0x56, 0x2D, 0x12

class App:
    def __init__(self):
        self.app = tb.Window(themename=THEME)
        self.app.title(APP)
        self.app.geometry("520x448")
        self.app.resizable(False, False)
        try:
            self._icon = tk.PhotoImage(data=ICON_B64)
            self.app.iconphoto(True, self._icon)
        except Exception:
            pass
        self.app.attributes("-topmost", True)
        self.count = 0
        self.cur = ""
        self.running = False
        self.events = queue.Queue()
        self.auto = tb.BooleanVar(value=True)
        self.join = tb.BooleanVar(value=False)
        self._prev_v = False
        self._build()
        self._pump()
        self.app.place_window_center()

    def _build(self):
        root = self.app
        head = tb.Frame(root, padding=(18, 16, 18, 0)); head.pack(fill="x")
        tb.Label(head, text="物品", width=4, anchor="w").pack(side="left")
        self.v_item = tb.StringVar()
        e1 = tb.Entry(head, textvariable=self.v_item); e1.pack(side="left", fill="x", expand=True)
        tb.Label(head, text="话题", width=4, anchor="w").pack(side="left", padx=(12, 0))
        self.v_topic = tb.StringVar()
        e2 = tb.Entry(head, textvariable=self.v_topic); e2.pack(side="left", fill="x", expand=True)
        e1.bind("<Return>", lambda _e: self.start())
        e2.bind("<Return>", lambda _e: self.start())

        bar = tb.Frame(root, padding=(18, 12, 18, 0)); bar.pack(fill="x")
        tb.Button(bar, text="开始", bootstyle="primary", width=8,
                  command=self.start).pack(side="left")
        tb.Button(bar, text="下一句", bootstyle="secondary-outline", width=8,
                  command=self.next).pack(side="left", padx=8)
        tb.Button(bar, text="停", bootstyle="danger-link", width=4,
                  command=self.stop).pack(side="left")
        tb.Checkbutton(bar, text="自动换句", variable=self.auto,
                       bootstyle="round-toggle").pack(side="right")

        card = tb.Frame(root, padding=(18, 12, 18, 0)); card.pack(fill="both", expand=True)
        self.card = tb.Text(card, height=6, wrap="char", relief="flat", borderwidth=0,
                            font=("Microsoft YaHei UI", 11), padx=12, pady=10, state="disabled")
        self.card.pack(fill="both", expand=True)
        self.card.configure(background="#f7f8fa", foreground="#2b2b2b")

        foot = tb.Frame(root, padding=(18, 10, 18, 0)); foot.pack(fill="x")
        self.v_pos = tb.StringVar(value="未开始")
        tb.Label(foot, textvariable=self.v_pos, bootstyle="secondary",
                 font=("Microsoft YaHei UI", 9)).pack(side="left")
        tb.Button(foot, text="复制", bootstyle="link", width=4,
                  command=self.copy).pack(side="right")
        tb.Checkbutton(foot, text="拼两句", variable=self.join,
                       bootstyle="round-toggle").pack(side="right", padx=(0, 12))

        self.v_src = tb.StringVar(value="")
        self.v_tip = tb.StringVar(value="填物品与话题，点开始")
        bottom = tb.Frame(root, padding=(18, 2, 18, 10)); bottom.pack(fill="x")
        tb.Label(bottom, textvariable=self.v_src, bootstyle="secondary",
                 font=("Microsoft YaHei UI", 9), anchor="w").pack(fill="x")
        tb.Label(bottom, textvariable=self.v_tip, bootstyle="secondary",
                 font=("Microsoft YaHei UI", 9), anchor="w").pack(fill="x", pady=(2, 0))

    # ---------- 行为 ----------
    def _safe(self, fn):
        try:
            fn()
        except Exception as ex:
            import traceback
            traceback.print_exc()
            self.v_tip.set("出错：%s" % ex)

    def start(self):
        self._safe(self._start)

    def _start(self):
        self.running = True
        self.count = 0
        self.next()

    def stop(self):
        self.running = False
        self.v_tip.set("已停止 · 共发 %d 句" % self.count)

    def next(self):
        self._safe(self._next)

    def _next(self):
        line, rec = make_one(self.v_item.get(), self.v_topic.get(), self.join.get())
        if not line:
            self.v_tip.set("没货了，换个物品试试")
            return
        self.cur = line
        set_clip(line)
        self.count += 1
        self.running = True
        self._render(rec)
        self.v_tip.set("第 %d 句已复制 · 回游戏 Ctrl+V" % self.count)
        if self.app.state() == "normal":
            self.app.after(700, self.app.withdraw)

    def _render(self, rec=None):
        self.card.configure(state="normal")
        self.card.delete("1.0", "end")
        self.card.insert("end", self.cur)
        self.card.configure(state="disabled")
        self.v_pos.set("第 %d 句 · %d 字" % (self.count, len(self.cur)))
        if rec:
            self.v_src.set("出处：%s%s%s" % (
                rec.get("game", ""), "／" if rec.get("game") and rec.get("src") else "",
                rec.get("src", "")) or "出处：圣经原文")

    def copy(self):
        if self.cur:
            set_clip(self.cur)
            self.v_tip.set("已复制")

    # ---------- 粘贴检测 ----------
    def _pump(self):
        try:
            down = bool(user32.GetAsyncKeyState(VK_V) & 0x8000) or bool(user32.GetAsyncKeyState(VK_INSERT) & 0x8000)
            ctrl = bool(user32.GetAsyncKeyState(VK_CONTROL) & 0x8000) or bool(user32.GetAsyncKeyState(VK_MENU) & 0x8000)
            if down and not self._prev_v and ctrl and self.auto.get() and self.running:
                self.events.put("paste")
            self._prev_v = down
        except Exception:
            pass
        try:
            while True:
                ev = self.events.get_nowait()
                if ev == "paste":
                    self.app.after(150, self._next)
        except queue.Empty:
            pass
        self.app.after(45, self._pump)

    def run(self):
        self.app.mainloop()

def selftest(item, topic, n=10):
    for i in range(n):
        line, rec = make_one(item, topic, False)
        flag = "OK " if len(line) <= MAX_CHARS else "OVER"
        print("%2d %s %-3d %s" % (i + 1, flag, len(line), line))
    return 0

def uitest(item, topic):
    app = App()
    app.v_item.set(item)
    app.v_topic.set(topic)
    res = {"ok": False}
    def p1():
        app.start()
        res["l1"] = get_clip()
        res["c1"] = app.cur
    def p2():
        app.next()
        res["l2"] = get_clip()
        res["c2"] = app.cur
        ok = (res["l1"] == res["c1"] and res["l2"] == res["c2"]
              and res["l1"] != res["l2"] and len(res["l1"]) <= MAX_CHARS)
        print("L1 ok:", res["l1"] == res["c1"], "| L2 ok:", res["l2"] == res["c2"])
        print("L1:", res["l1"])
        print("L2:", res["l2"])
        print("UITEST:", "PASS" if ok else "FAIL")
        res["ok"] = ok
        app.app.destroy()
    app.app.after(600, p1)
    app.app.after(1500, p2)
    app.app.mainloop()
    return 0 if res["ok"] else 2

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", nargs="?")
    ap.add_argument("--topic", default="")
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--uitest", nargs="?")
    a = ap.parse_args()
    if a.uitest is not None:
        sys.exit(uitest(a.uitest, a.topic))
    if a.dump is not None:
        sys.exit(selftest(a.dump, a.topic, a.n))
    App().run()
