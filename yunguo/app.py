# -*- coding: utf-8 -*-
"""云果拍卖助手 v2 — 星布谷地「梗力收购」圣经句组
输入物品与话题 -> 匹配一条圣经 -> 拆成句组 -> 逐句进剪贴板，粘贴后自动换下一句。
不截图、不识别、不联网、不写盘。
"""
import re, sys, json, time, threading, ctypes, argparse
from ctypes import wintypes

APP, VER = "云果拍卖助手", "2.0.0"
DATA = __DATA__
ENTRIES = DATA["entries"]
KUANG = DATA["kuang"]
BAN = DATA["ban"]

user32 = ctypes.WinDLL("user32", use_last_error=True)
try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try: user32.SetProcessDPIAware()
    except Exception: pass

# ---------------- 剪贴板 ----------------
k32 = ctypes.windll.kernel32
k32.GlobalAlloc.restype = ctypes.c_void_p
k32.GlobalLock.restype = ctypes.c_void_p
k32.GlobalLock.argtypes = [ctypes.c_void_p]
k32.GlobalUnlock.argtypes = [ctypes.c_void_p]

def set_clip(text):
    for _ in range(5):
        if user32.OpenClipboard(None):
            break
        time.sleep(0.05)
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

# ---------------- 预处理 ----------------
MEASURE = "个只把条张本块根袋瓶碗盏颗枚件双匹口朵粒片串盒箱包台部辆架支面罐"
def clean_item(s):
    s = (s or "").strip()
    s = re.sub(r"^[一两二三四五六七八九十几0-9]+\s*[" + MEASURE + r"]\s*的?", "", s)
    s = re.sub(r"^(这|那)[个只条张本把袋瓶碗块根](的)?", "", s)
    return s.strip()

UNIT_MAP = [("辣椒","袋"),("椒","袋"),("种子","粒"),("麦","把"),("花","朵"),("鱼","条"),
            ("汤","碗"),("酒","瓶"),("书","本"),("纸","张"),("票","张"),("椅子","把"),
            ("凳","把"),("菇","朵"),("菌","朵"),("石","块"),("矿","块"),("木","根"),
            ("刀","把"),("伞","把"),("钟","个"),("表","块"),("咖啡","杯"),("玩偶","个"),
            ("立牌","个"),("徽章","枚"),("药","份"),("布","匹"),("衣","件"),("鞋","双"),
            ("锅","口"),("灯","盏"),("星","颗"),("糖","颗"),("果","颗"),("肉","块"),
            ("饼","张"),("面","把"),("米","袋"),("茶","罐"),("笔","支"),("扇","把"),
            ("干货","袋"),("家具","件"),("椅子","把")]
def unit_of(item):
    for k, u in UNIT_MAP:
        if k in item: return u
    return "个"

def sanitize(s):
    for bad in BAN:
        s = s.replace(bad, "那家")
    for k, v in KUANG.items():
        s = s.replace(k, v)
    return s

SPLIT = re.compile(r"(?<=[。！？；!?;])")
def to_lines(text):
    out = []
    for chunk in text.split("\n"):
        for s in SPLIT.split(chunk):
            s = sanitize(s.strip())
            if len(s) >= 5:
                out.append(s)
    return out

def score(e, item, topic):
    s = 0
    for tag in e.get("tags", []):
        if tag and tag in (item or ""): s += 8
        if tag and tag in (topic or ""): s += 5
    if e.get("name") and e["name"] in ((item or "") + (topic or "")): s += 12
    if e.get("game") == "通用": s -= 3
    return s

def build(item_raw, topic_raw, rotate=0):
    item = clean_item(item_raw)
    unit = unit_of(item)
    cands = sorted(((score(e, item, topic_raw), e) for e in ENTRIES), key=lambda t: -t[0])
    if cands and cands[0][0] <= 0:
        cands = sorted(((score(e, item, topic_raw) + (4 if e.get("kind") == "典籍" else 0), e)
                        for e in ENTRIES), key=lambda t: -t[0])
    best = cands[0][0] if cands else 0
    floor = max(4, best - 6)
    top = [e for sc, e in cands[:6] if sc >= floor] or [cands[0][1]]
    if rotate:
        top = top[rotate % len(top):] + top[:rotate % len(top)]
    lines, used = [], []
    for e in top:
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

# ---------------- 键盘钩子 ----------------
WH_KEYBOARD_LL, WM_KEYDOWN, VK_CONTROL, VK_V, VK_INSERT = 13, 0x0100, 0x11, 0x56, 0x2D
class KBD(ctypes.Structure):
    _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_void_p)]
HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_int, wintypes.WPARAM, ctypes.POINTER(KBD))

# ---------------- 界面 ----------------
import ttkbootstrap as tb
from ttkbootstrap.constants import *

class App:
    def __init__(self):
        self.style = tb.Style(theme="cosmo")
        self.root = self.style.master
        self.root.title(APP)
        self.root.geometry("470x390")
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        self.lines, self.idx = [], 0
        self.auto = tb.BooleanVar(value=True)
        self._hook = None
        self._build()
        self._bind_hotkeys()
        self._install_hook()

    def _build(self):
        pad = {"padx": 14, "pady": (10, 0)}
        f1 = tb.Frame(self.root); f1.pack(fill="x", **pad)
        tb.Label(f1, text="物品", width=4).pack(side="left")
        self.v_item = tb.StringVar()
        tb.Entry(f1, textvariable=self.v_item).pack(side="left", fill="x", expand=True, padx=(0, 10))
        tb.Label(f1, text="话题", width=4).pack(side="left")
        self.v_topic = tb.StringVar()
        tb.Entry(f1, textvariable=self.v_topic).pack(side="left", fill="x", expand=True)

        f2 = tb.Frame(self.root); f2.pack(fill="x", padx=14, pady=(10, 0))
        tb.Button(f2, text="确认", bootstyle="primary", command=self.go).pack(side="left", fill="x", expand=True)
        tb.Button(f2, text="换一条", bootstyle="secondary-outline", command=self.rego, width=8).pack(side="left", padx=(8, 0))

        self.card = tb.Text(self.root, height=7, wrap="char", font=("Microsoft YaHei UI", 11),
                            state="disabled", borderwidth=1, relief="solid")
        self.card.pack(fill="both", expand=True, padx=14, pady=(12, 0))
        self.card.configure(background="#ffffff")

        f3 = tb.Frame(self.root); f3.pack(fill="x", padx=14, pady=(10, 0))
        self.v_pos = tb.StringVar(value="第 0 / 0 句")
        tb.Label(f3, textvariable=self.v_pos, bootstyle="secondary").pack(side="left")
        tb.Button(f3, text="复制", bootstyle="secondary-outline", width=6, command=self.copy).pack(side="right")
        tb.Button(f3, text="下一句", bootstyle="secondary-outline", width=7, command=self.next).pack(side="right", padx=6)
        tb.Button(f3, text="上一句", bootstyle="secondary-outline", width=7, command=self.prev).pack(side="right")

        f4 = tb.Frame(self.root); f4.pack(fill="x", padx=14, pady=(12, 12))
        tb.Checkbutton(f4, text="粘贴后自动换句", variable=self.auto, bootstyle="round-toggle").pack(side="left")
        self.v_tip = tb.StringVar(value="填好点确认，回游戏 Ctrl+V")
        tb.Label(f4, textvariable=self.v_tip, bootstyle="secondary").pack(side="right")

    # --- 数据动作 ---
    def go(self):
        lines, used = build(self.v_item.get(), self.v_topic.get(), 0)
        if not lines:
            self.v_tip.set("没匹配到，换个词试试"); return
        self.lines, self.idx = lines, 0
        self._show()
        set_clip(self.lines[0])
        self.idx = 1
        self._pos()
        self.v_tip.set("已复制第 1 句，回游戏 Ctrl+V")
        self.root.after(600, self.root.withdraw)

    def rego(self):
        if not self.lines: return
        lines, _ = build(self.v_item.get(), self.v_topic.get(), self.idx + 1)
        if lines:
            self.lines, self.idx = lines, 1
            set_clip(lines[0]); self._show(); self._pos()
            self.v_tip.set("已换一条，回游戏 Ctrl+V")
            self.root.after(600, self.root.withdraw)

    def _show(self):
        self.card.configure(state="normal")
        self.card.delete("1.0", "end")
        self.card.insert("end", self.lines[self.idx - 1] if self.idx else "")

    def _pos(self):
        self.v_pos.set("第 %d / %d 句" % (min(self.idx, len(self.lines)), len(self.lines)))

    def next(self, event=None):
        if not self.lines: return
        if self.idx < len(self.lines):
            set_clip(self.lines[self.idx]); self.idx += 1
        else:
            set_clip(self.lines[-1])
        self._show(); self._pos()

    def prev(self, event=None):
        if not self.lines: return
        self.idx = max(1, self.idx - 1)
        set_clip(self.lines[self.idx - 1]); self._show(); self._pos()

    def copy(self):
        if self.lines:
            set_clip(self.lines[max(0, self.idx - 1)])
            self.v_tip.set("已复制")

    # --- 钩子 ---
    def _install_hook(self):
        def cb(nCode, wParam, kb):
            try:
                if nCode == 0 and wParam == WM_KEYDOWN and kb.contents.vkCode in (VK_V, VK_INSERT):
                    if user32.GetAsyncKeyState(VK_CONTROL) & 0x8000:
                        self.root.after(170, self._after_paste)
            except Exception:
                pass
            return user32.CallNextHookEx(None, nCode, wParam, kb)
        self._proc = HOOKPROC(cb)
        self._hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._proc, None, 0)
        def loop():
            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        threading.Thread(target=loop, daemon=True).start()

    def _after_paste(self):
        if self.auto.get() and self.lines and self.idx < len(self.lines):
            set_clip(self.lines[self.idx]); self.idx += 1; self._pos()
            if not self.root.winfo_viewable():
                pass

    def _bind_hotkeys(self):
        self.root.bind_all("<F9>", lambda e: self.next())
        self.root.bind_all("<F8>", lambda e: self.next())
        def show():
            self.root.deiconify(); self.root.lift()
        self.root.bind_all("<F7>", lambda e: show())

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--dump"); a = ap.parse_args()
    if a.dump:
        lines, used = build(a.dump, "", 0)
        print("HIT:", [(e["game"], e["name"], e["kind"]) for e in used])
        for i, l in enumerate(lines, 1): print(i, l)
    else:
        App().run()
