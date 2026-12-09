# -*- coding: utf-8 -*-
"""云果拍卖助手 — 星布谷地「梗力收购」圣经句组
物品 + 话题 -> 一条圣经 -> 拆句 -> 逐句进剪贴板，粘贴后自动换下一句。
不截图、不识别、不联网、不写盘（除 --selftest 自检）。
"""
import re, sys, json, time, queue, threading, ctypes, argparse
from ctypes import wintypes

APP, VER = "云果拍卖助手", "2.1.0"
DATA = __DATA__
ENTRIES = DATA["entries"]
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
    """写入剪贴板并回读校验，失败重试（Tk 初始化阶段偶发抢占）"""
    for _ in range(3):
        _set_clip_once(text)
        time.sleep(0.02)
        if get_clip() == text:
            return True
    return False

# ---------------- 语料处理 ----------------
MEASURE = "个只把条张本块根袋瓶碗盏颗枚件双匹口朵粒片串盒箱包台部辆架支面罐"

# 单句字数上限：游戏输入框普遍很短，超过会被截断或发不出去
MAX_CHARS = 40

# 其它游戏/厂商名 -> 场内代称（避免审核与引战）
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
# 联系方式类（游戏内会直接禁言）
CONTACT = re.compile(r"(个?[qQ]{2}|威信|微信|vx|VX|v信|企鹅|群号|加群|私聊|代肝|代练)")
def clean_item(s):
    s = (s or "").strip()
    s = re.sub(r"^[一两二三四五六七八九十几0-9]+\s*[" + MEASURE + r"]\s*的?", "", s)
    s = re.sub(r"^(这|那)[个只条张本把袋瓶碗块根](的)?", "", s)
    return s.strip()

UNIT_MAP = [("辣椒","袋"),("椒","袋"),("种子","粒"),("麦","把"),("花","朵"),("鱼","条"),
            ("汤","碗"),("酒","瓶"),("书","本"),("纸","张"),("票","张"),("椅","把"),
            ("凳","把"),("菇","朵"),("菌","朵"),("石","块"),("矿","块"),("木","根"),
            ("刀","把"),("伞","把"),("钟","个"),("表","块"),("咖啡","杯"),("玩偶","个"),
            ("立牌","个"),("徽章","枚"),("药","份"),("布","匹"),("衣","件"),("鞋","双"),
            ("锅","口"),("灯","盏"),("星","颗"),("糖","颗"),("果","颗"),("肉","块"),
            ("饼","张"),("面","把"),("米","袋"),("茶","罐"),("笔","支"),("扇","把"),
            ("干货","袋"),("家具","件"),("龙虾","只"),("虾","只"),("蟹","只"),("贝","只"),
            ("瓜","个"),("菠萝","个")]
def unit_of(item):
    for k, u in UNIT_MAP:
        if k in item: return u
    return "个"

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
    """把超长句按标点切成多句，保证每句不超过 limit"""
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
    out = []
    for seg in parts:
        while len(seg) > limit:
            out.append(seg[:limit])
            seg = seg[limit:]
        if seg.strip():
            out.append(seg.strip().rstrip("，、；：,;:"))
    return [x for x in out if x.strip()]

SPLIT = re.compile(r"(?<=[。！？；!?;])")
def to_lines(text):
    out = []
    for chunk in (text or "").split("\n"):
        for s in SPLIT.split(chunk):
            for piece in split_len(sanitize(s.strip())):
                if len(piece) >= 4:
                    out.append(piece)
    return out

# 词义扩展：物品/话题不在 tags 里时，用联想词兜底
SYN_GROUPS = [
    (("龙虾", "虾", "蟹", "贝", "海鲜", "鱼", "蛤", "螺"), ["海鲜", "鱼", "火锅", "辣", "吃"]),
    (("菠萝", "苹果", "桃", "梨", "果", "瓜", "莓", "橘"), ["果", "桃", "水果", "甜"]),
    (("惊心动魄", "刺激", "紧张", "心跳", "恐怖", "吓人", "惊悚"), ["悬疑", "智斗", "汗", "恐怖", "心跳"]),
    (("剑", "刀", "枪", "弓", "斧"), ["刀", "武器", "战斗"]),
    (("花", "草", "树", "叶"), ["花", "种子", "种"]),
    (("雨", "雪", "风", "云"), ["雨", "天气", "夜"]),
    (("钱", "币", "金", "宝"), ["钱", "宝", "补偿"]),
    (("船", "车", "票", "箱"), ["跑", "离开", "旅行"]),
    (("书", "信", "纸", "笔"), ["书", "信", "诗"]),
    (("灯", "火", "光", "星"), ["光", "星", "夜"]),
    (("狗", "猫", "鸟", "虫"), ["虫", "小动物", "伙伴"]),
]

def hints(text):
    out = []
    for trig, words in SYN_GROUPS:
        if any(w in text for w in trig):
            out.extend(words)
    return out

def score(e, item, topic):
    s = 0
    hay = (item or "") + (topic or "")
    hint = hints(hay)
    for tag in e.get("tags", []):
        if tag and tag in (item or ""): s += 8
        if tag and tag in (topic or ""): s += 5
        if tag and tag not in hay and tag in hint: s += 4
    if e.get("name") and e["name"] in hay: s += 12
    if e.get("game") and len(e["game"]) >= 2 and e["game"] in hay: s += 15
    if e.get("game") == "通用": s -= 3
    return s

def build(item_raw, topic_raw, rotate=0):
    item = clean_item(item_raw)
    unit = unit_of(item)
    def _key(t):
        return (-t[0], -len(t[1].get("text", "")))
    cands = sorted(((score(e, item, topic_raw), e) for e in ENTRIES), key=_key)
    if cands and cands[0][0] <= 0:
        cands = sorted(((score(e, item, topic_raw) + (4 if e.get("kind") == "典籍" else 0), e)
                        for e in ENTRIES), key=_key)
    best = cands[0][0] if cands else 0
    floor = max(4, best - 6)
    tops = [e for sc, e in cands[:6] if sc >= floor] or [cands[0][1]]
    if len(tops) < 3:                      # 命中太少时放宽，保证句组够长
        for _sc, _e in cands[:4]:
            if _sc <= 0:
                continue
            if _e not in tops:
                tops.append(_e)
            if len(tops) >= 3:
                break
    if rotate and len(tops) > 1:
        k = rotate % len(tops)
        tops = tops[k:] + tops[:k]
    lines, used = [], []
    for e in tops:
        swap = e.get("swap") or {}
        for s in to_lines(e.get("text", "")):
            for k, v in swap.items():
                s = s.replace(k, v)
            s = s.replace("{ITEM}", item).replace("{UNIT}", unit)
            if s not in lines:
                lines.append(s)
                if e not in used: used.append(e)
        if len(lines) >= 4:
            break
    return lines[:10], used

# ---------------- 按键轮询（不挂钩子，不拦输入） ----------------
VK_CONTROL, VK_V, VK_INSERT, VK_MENU = 0x11, 0x56, 0x2D, 0x12

# ---------------- 界面 ----------------
import ttkbootstrap as tb
from ttkbootstrap.constants import *
import tkinter as tk

THEME = "cosmo"
ICON_B64 = "__ICON__"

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
        self.lines, self.idx, self.rot = [], 0, 0
        self.events = queue.Queue()
        self.auto = tb.BooleanVar(value=True)
        self._build()
        self._hooks()
        self._pump()
        self.app.place_window_center()

    # ---------- 布局 ----------
    def _build(self):
        root = self.app
        head = tb.Frame(root, padding=(18, 16, 18, 0))
        head.pack(fill="x")
        tb.Label(head, text="物品", width=4, anchor="w").pack(side="left")
        self.v_item = tb.StringVar()
        e1 = tb.Entry(head, textvariable=self.v_item)
        e1.pack(side="left", fill="x", expand=True)
        tb.Label(head, text="话题", width=4, anchor="w").pack(side="left", padx=(12, 0))
        self.v_topic = tb.StringVar()
        e2 = tb.Entry(head, textvariable=self.v_topic)
        e2.pack(side="left", fill="x", expand=True)
        e1.bind("<Return>", lambda _e: self.go())
        e2.bind("<Return>", lambda _e: self.go())

        bar = tb.Frame(root, padding=(18, 12, 18, 0))
        bar.pack(fill="x")
        tb.Button(bar, text="确认", bootstyle="primary", width=9,
                  command=self.go).pack(side="left")
        tb.Button(bar, text="换一条", bootstyle="secondary-outline", width=7,
                  command=self.rego).pack(side="left", padx=8)
        tb.Checkbutton(bar, text="自动换句", variable=self.auto,
                       bootstyle="round-toggle").pack(side="right")

        card = tb.Frame(root, padding=(18, 12, 18, 0))
        card.pack(fill="both", expand=True)
        self.card = tb.Text(card, height=6, wrap="char", relief="flat", borderwidth=0,
                            font=("Microsoft YaHei UI", 11), padx=12, pady=10,
                            state="disabled")
        self.card.pack(fill="both", expand=True)
        self.card.configure(background="#f7f8fa", foreground="#2b2b2b")

        foot = tb.Frame(root, padding=(18, 10, 18, 0))
        foot.pack(fill="x")
        self.v_pos = tb.StringVar(value="第 0 / 0 句")
        tb.Label(foot, textvariable=self.v_pos, bootstyle="secondary",
                 font=("Microsoft YaHei UI", 9)).pack(side="left")
        tb.Button(foot, text="复制", bootstyle="link", width=4,
                  command=self.copy).pack(side="right")
        tb.Button(foot, text="下一句", bootstyle="link", width=5,
                  command=self.next).pack(side="right", padx=2)
        tb.Button(foot, text="上一句", bootstyle="link", width=5,
                  command=self.prev).pack(side="right")

        self.v_src = tb.StringVar(value="")
        self.v_tip = tb.StringVar(value="就绪 · 填物品与话题")
        bottom = tb.Frame(root, padding=(18, 2, 18, 10))
        bottom.pack(fill="x")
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
            self.v_tip.set("出错：%s" % ex)
            traceback.print_exc()
            try:
                from tkinter import messagebox
                messagebox.showerror(APP, "%s\n\n%s" % (ex, traceback.format_exc()[-600:]))
            except Exception:
                pass

    def go(self):
        self._safe(self._go)

    def _go(self):
        lines, used = build(self.v_item.get(), self.v_topic.get(), 0)
        if not lines:
            self.v_tip.set("没匹配到，换个词试试")
            return
        self.lines, self.idx, self.rot = lines, 1, 0
        set_clip(lines[0])
        self._render()
        self.v_tip.set("第 1 句已复制 · 回游戏 Ctrl+V")
        self.app.after(700, self.app.withdraw)

    def rego(self):
        self._safe(self._rego)

    def _rego(self):
        if not self.lines:
            self._go(); return
        self.rot += 1
        lines, used = build(self.v_item.get(), self.v_topic.get(), self.rot)
        if not lines:
            return
        self.lines, self.idx = lines, 1
        set_clip(lines[0])
        self._render()
        self.v_tip.set("已换一条 · 第 1 句已复制")
        self.app.after(700, self.app.withdraw)

    def _render(self):
        cur = self.lines[self.idx - 1] if 0 < self.idx <= len(self.lines) else ""
        self.card.configure(state="normal")
        self.card.delete("1.0", "end")
        self.card.insert("end", cur)
        self.card.configure(state="disabled")
        self.v_pos.set("第 %d / %d 句 · %d 字" % (max(1, self.idx), len(self.lines), len(cur)))

    def next(self):
        if not self.lines: return
        if self.idx < len(self.lines):
            set_clip(self.lines[self.idx]); self.idx += 1
        else:
            set_clip(self.lines[-1])
        self._render()

    def prev(self):
        if not self.lines: return
        self.idx = max(1, self.idx - 1)
        set_clip(self.lines[self.idx - 1]); self._render()

    def copy(self):
        if self.lines and 0 < self.idx <= len(self.lines):
            set_clip(self.lines[self.idx - 1]); self.v_tip.set("已复制")

    # ---------- 钩子与轮询 ----------
    def _hooks(self):
        self._prev_v = False

    def _poll_keys(self):
        try:
            down = bool(user32.GetAsyncKeyState(VK_V) & 0x8000) or bool(user32.GetAsyncKeyState(VK_INSERT) & 0x8000)
            ctrl = bool(user32.GetAsyncKeyState(VK_CONTROL) & 0x8000) or bool(user32.GetAsyncKeyState(VK_MENU) & 0x8000)
            if down and not self._prev_v and ctrl:
                self.events.put("paste")
            self._prev_v = down
        except Exception:
            pass

    def _pump(self):
        self._poll_keys()
        try:
            while True:
                ev = self.events.get_nowait()
                if ev == "paste" and self.auto.get() and self.lines:
                    self.app.after(170, self._after_paste)
                elif ev == "show":
                    self.app.deiconify(); self.app.lift()
        except queue.Empty:
            pass
        self.app.after(45, self._pump)

    def _after_paste(self):
        if self.lines and self.idx < len(self.lines):
            set_clip(self.lines[self.idx]); self.idx += 1
            self._render()

    def run(self):
        self.app.mainloop()

def selftest(item, topic):
    lines, used = build(item, topic)
    print("HIT:", [(e["game"], e["name"], e["kind"]) for e in used])
    ok = set_clip(lines[0]) if lines else False
    for i, l in enumerate(lines, 1):
        print("%d %s" % (i, l))
    back = get_clip()
    print("CLIP_MATCH:", back == (lines[0] if lines else ""), "| set_ok:", ok)
    return 0 if (lines and back == lines[0]) else 1

def uitest(item, topic):
    """无交互自检：建窗 -> 确认 -> 校验剪贴板 -> 推进一句 -> 校验"""
    app = App()
    app.v_item.set(item)
    app.v_topic.set(topic)
    res = {"ok": False}
    def phase1():
        app.go()
        res["l1"] = get_clip()
        res["e0"] = app.lines[0] if app.lines else ""
    def phase2():
        app.next()
        res["l2"] = get_clip()
        res["e1"] = app.lines[1] if len(app.lines) > 1 else ""
        if res["e1"]:
            res["ok"] = (res["l1"] == res["e0"] and res["l2"] == res["e1"])
        else:
            res["ok"] = (res["l1"] == res["e0"])
            res["l2"] = res["l1"]
        print("L1==line1:", res["l1"] == res["e0"])
        print("L2==line2:", res["l2"] == res["e1"])
        print("UITEST:", "PASS" if res["ok"] else "FAIL")
        app.app.destroy()
    app.app.after(600, phase1)
    app.app.after(1400, phase2)
    app.app.mainloop()
    return 0 if res["ok"] else 2

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", nargs="?")
    ap.add_argument("--topic", default="")
    ap.add_argument("--uitest", nargs="?")
    a = ap.parse_args()
    if a.uitest is not None:
        sys.exit(uitest(a.uitest, a.topic))
    if a.dump is not None:
        sys.exit(selftest(a.dump, a.topic))
    App().run()
