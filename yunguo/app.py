# -*- coding: utf-8 -*-
"""云果拍卖助手 — 星布谷地 梗力收购 原文微调助手
纯视觉：截屏 -> OCR -> 匹配圣经 -> 原文微调 -> 填词。
不注入、不读内存、不联网、不落盘。
"""
import os, sys, json, time, queue, threading, ctypes, argparse
from ctypes import wintypes

APP = "云果拍卖助手"
VER = "1.0.0"
DATA = __DATA__

# ---------------- 数据 ----------------
ENTRIES = DATA["entries"]
KUANG = DATA["kuang"]          # 黑称 -> 巧称
BAN = DATA["ban"]              # 严禁出现的字面（辱骂型）

# ---------------- Win32 ----------------
user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try: user32.SetProcessDPIAware()
    except Exception: pass

SRCCOPY = 0x00CC0020
DIB_RGB_COLORS = 0
BI_RGB = 0

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
                ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]

class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]

def grab(x, y, w, h):
    """GDI 截屏，返回 BGRA 原始字节（无文件）"""
    hdc = user32.GetDC(None)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    gdi32.BitBlt(mdc, 0, 0, w, h, hdc, x, y, SRCCOPY)
    bi = BITMAPINFO()
    bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.bmiHeader.biWidth = w
    bi.bmiHeader.biHeight = -h
    bi.bmiHeader.biPlanes = 1
    bi.bmiHeader.biBitCount = 32
    bi.bmiHeader.biCompression = BI_RGB
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), DIB_RGB_COLORS)
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(mdc); user32.ReleaseDC(None, hdc)
    return buf.raw

# ---------------- OCR ----------------
_engine = None
def ocr_engine():
    global _engine
    if _engine is None:
        from winsdk.windows.media.ocr import OcrEngine
        from winsdk.windows.globalization import Language
        _engine = OcrEngine.try_create_from_language(Language("zh-Hans-CN")) \
               or OcrEngine.try_create_from_user_profile_languages()
    return _engine

def ocr_bgra(raw, w, h):
    """BGRA -> 文本行 [(text, x, y, w, h)]"""
    import asyncio
    from winsdk.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode
    from winsdk.windows.storage.streams import DataWriter
    dw = DataWriter(); dw.write_bytes(raw); buf = dw.detach_buffer()
    bmp = SoftwareBitmap.create_copy_from_buffer(buf, BitmapPixelFormat.BGRA8, w, h, BitmapAlphaMode.IGNORE)
    eng = ocr_engine()
    async def _run():
        return await eng.recognize_async(bmp)
    res = asyncio.run(_run())
    out = []
    for line in res.lines:
        r = line.words[0].bounding_rect
        rects = [x.bounding_rect for x in line.words]
        x0 = min(rr.x for rr in rects); y0 = min(rr.y for rr in rects)
        x1 = max(rr.x + rr.width for rr in rects); y1 = max(rr.y + rr.height for rr in rects)
        out.append((line.text, int(x0), int(y0), int(x1 - x0), int(y1 - y0)))
    out.sort(key=lambda t: (t[2] // 12, t[1]))
    return out

# ---------------- 文本处理 ----------------
import re
CJK = re.compile(r"[\u4e00-\u9fff]")
def norm(s):
    s = s.replace("\u3000", " ")
    s = re.sub(r"(?<=[\u4e00-\u9fff]) (?=[\u4e00-\u9fff])", "", s)
    s = re.sub(r"(?<=[0-9]) (?=[0-9])", "", s)
    return s.strip()

Q_KEYS = ("？", "?", "么", "为什么", "凭什么", "怎么", "难道", "确定", "是不是", "能证明", "有什么用")
TOPIC_KEYS = ("收购主题", "主题", "今日主题", "本场", "竞价")
WANT_KEYS = ("想收购", "收购品", "理想的", "要收购", "收购的是", "今天的收购")
MINE_KEYS = ("你的收购品", "已提交", "你提交", "我的收购品", "出售", "准备卖出")

def pick(lines, keys, exclude=None):
    for i, (t, *_rest) in enumerate(lines):
        tt = norm(t)
        if any(k in tt for k in keys):
            if exclude and any(k in tt for k in exclude):
                continue
            # 取冒号后的内容
            for sep in ("：", ":"):
                if sep in tt:
                    v = tt.rsplit(sep, 1)[1].strip()
                    v = re.sub(r"^(今日|本场|今天|当前)?(收购)?(主题|话题)[：: ]*", "", v).strip()
                    if 1 < len(v) <= 30:
                        return v
            return tt[:30]
    return ""

def parse(lines):
    texts = [norm(t) for t, *_ in lines]
    topic = pick(lines, TOPIC_KEYS)
    want = pick(lines, WANT_KEYS, exclude=TOPIC_KEYS)
    mine = pick(lines, MINE_KEYS)
    qs = [t for t in texts if any(k in t for k in Q_KEYS)]
    q = re.sub(r"^[^：:]{1,6}[：:]", "", qs[-1])[:60] if qs else ""
    return topic, want, mine, q, texts

# ---------------- 匹配与生成 ----------------
UNIT_MAP = [("辣椒","袋"),("种子","粒"),("麦","把"),("花","朵"),("鱼","条"),("汤","碗"),
            ("酒","瓶"),("书","本"),("纸","张"),("票","张"),("椅子","把"),("凳","把"),
            ("菇","朵"),("菌","朵"),("石","块"),("矿","块"),("木","根"),("刀","把"),
            ("伞","把"),("表","块"),("钟","个"),("杯","个"),("咖啡","杯"),("玩偶","个"),
            ("立牌","个"),("徽章","枚"),("药","份"),("布","匹"),("衣","件"),("鞋","双"),
            ("箱","个"),("锅","口"),("灯","盏"),("星","颗"),("糖","颗"),("果","颗"),
            ("椒","袋"),("干货","袋"),("肉","块"),("饼","张"),("面","把"),("米","袋"),
            ("茶","罐"),("笔","支"),("琴","把"),("扇","把"),("旗","面")]
def unit_of(item):
    for k, u in UNIT_MAP:
        if k in item: return u
    return "个"

MEASURE = "个只把条张本块根袋瓶碗盏颗枚件双匹口朵粒片串盒箱包台部辆架"
def clean_item(s):
    s = (s or "").strip()
    s = re.sub(r"^[一两二三四五六七八九十几0-9]+s*[" + MEASURE + r"]s*的?", "", s)
    s = re.sub(r"^(这|那)[个只条张本把袋瓶碗块根](的)?", "", s)
    return s.strip() or "这件东西"

def score_entry(e, fields):
    s = 0
    topic, want, mine, q = fields
    for tag in e["tags"]:
        if tag and tag in (mine or ""): s += 4
        if tag and tag in (want or ""): s += 4
        if tag and tag in (topic or ""): s += 3
        if tag and tag in (q or ""): s += 1
    for tag in e["tags"]:
        if tag and tag in e["name"]: s += 1
    return s

def sanitize(s):
    for bad in BAN:
        s = s.replace(bad, "那家")
    for k, v in KUANG.items():
        s = s.replace(k, v)
    return s

def gen(item, fields, seed=0, prefer=None):
    item = clean_item(item)
    pool = [e for e in ENTRIES if e.get("recipes")]
    if prefer:
        pool = [e for e in pool if e["id"] == prefer] or pool
    scored = sorted(((score_entry(e, fields), e) for e in pool), key=lambda t: -t[0])
    best = [e for s, e in scored if s == scored[0][0]] or [scored[0][1]]
    e = best[seed % len(best)]
    r = e["recipes"][seed % len(e["recipes"])]
    body = r["b"].replace("{ITEM}", item).replace("{UNIT}", unit_of(item))
    return sanitize(body), e

# ---------------- 输入 ----------------
VK_CONTROL, VK_V, VK_RETURN = 0x11, 0x56, 0x0D
def paste_text(s):
    try:
        r = ctypes.windll.user32.OpenClipboard(0)
        if r:
            ctypes.windll.user32.EmptyClipboard()
            data = ctypes.create_unicode_buffer(s)
            GMEM_MOVEABLE = 0x0002
            k32 = ctypes.windll.kernel32
            k32.GlobalAlloc.restype = ctypes.c_void_p
            h = k32.GlobalAlloc(GMEM_MOVEABLE, ctypes.sizeof(data))
            p = k32.GlobalLock(ctypes.c_void_p(h))
            ctypes.memmove(p, data, ctypes.sizeof(data))
            k32.GlobalUnlock(ctypes.c_void_p(h))
            ctypes.windll.user32.SetClipboardData(13, ctypes.c_void_p(h))
            ctypes.windll.user32.CloseClipboard()
    except Exception:
        pass
    time.sleep(0.05)
    user32.keybd_event(VK_CONTROL, 0, 0, 0)
    user32.keybd_event(VK_V, 0, 0, 0)
    user32.keybd_event(VK_V, 0, 2, 0)
    user32.keybd_event(VK_CONTROL, 0, 2, 0)

# ---------------- 主界面 ----------------
import tkinter as tk
from tkinter import ttk, scrolledtext

class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(APP + " v" + VER)
        self.root.geometry("760x560+60+60")
        self.root.attributes("-topmost", True)
        self.region = None
        self.last = None
        self.seed = 0
        self.q = queue.Queue()
        self._build()
        self._hotkeys()
        self.root.after(80, self._pump)

    def _build(self):
        bar = ttk.Frame(self.root, padding=6); bar.pack(fill="x")
        self.status = tk.StringVar(value="F7 框选区域 · F8 识别 · F10 换一句 · F9 填入 · 不联网不落盘")
        ttk.Label(bar, textvariable=self.status, foreground="#7a4a2a").pack(side="left")
        body = ttk.Frame(self.root, padding=(6, 0)); body.pack(fill="both", expand=True)
        left = ttk.LabelFrame(body, text="识别原文（OCR）"); left.pack(side="left", fill="both", expand=True)
        self.txt = scrolledtext.ScrolledText(left, height=18, font=("Microsoft YaHei UI", 9))
        self.txt.pack(fill="both", expand=True, padx=4, pady=4)
        right = ttk.LabelFrame(body, text="四项要素（可手改）"); right.pack(side="left", fill="both", padx=(6, 0))
        self.v_topic = tk.StringVar(); self.v_want = tk.StringVar()
        self.v_mine = tk.StringVar(); self.v_q = tk.StringVar()
        for label, var in (("话题／主题", self.v_topic), ("理想物品", self.v_want),
                           ("我的物品", self.v_mine), ("拍卖问题", self.v_q)):
            f = ttk.Frame(right); f.pack(fill="x", pady=3)
            ttk.Label(f, text=label, width=8).pack(side="left")
            ttk.Entry(f, textvariable=var, width=22).pack(side="left", fill="x", expand=True)
        gen = ttk.LabelFrame(self.root, text="圣经微调（原文改写≤3处）", padding=4)
        gen.pack(fill="both", expand=True, padx=6, pady=4)
        self.out = tk.Text(gen, height=8, font=("Microsoft YaHei UI", 10), wrap="char")
        self.out.pack(fill="both", expand=True)
        self.v_src = tk.StringVar(value="")
        ttk.Label(gen, textvariable=self.v_src, foreground="#666").pack(anchor="w")
        btns = ttk.Frame(self.root, padding=6); btns.pack(fill="x")
        for text, cmd in (("框选 F7", self.choose_region), ("识别 F8", self.capture),
                          ("换一句 F10", self.regen), ("填入 F9", self.fill), ("复制", self.copy)):
            ttk.Button(btns, text=text, command=cmd, width=11).pack(side="left", padx=3)
        self.top = tk.BooleanVar(value=True)
        ttk.Checkbutton(btns, text="置顶", variable=self.top,
                        command=lambda: self.root.attributes("-topmost", self.top.get())).pack(side="right")

    # ---- 区域选择 ----
    def choose_region(self):
        self.root.withdraw()
        time.sleep(0.25)
        sel = tk.Toplevel()
        sel.attributes("-fullscreen", True, "-alpha", 0.25, "-topmost", True)
        sel.configure(bg="black")
        cv = tk.Canvas(sel, bg="black", highlightthickness=0); cv.pack(fill="both", expand=True)
        cv.create_text(30, 24, text="拖拽框选拍卖会对话区域，Esc 取消", fill="white",
                       font=("Microsoft YaHei UI", 14), anchor="w")
        box = {}
        def down(e): box["x"], box["y"] = e.x_root, e.y_root; box["r"] = cv.create_rectangle(e.x, e.y, e.x, e.y, outline="#ffb347", width=3)
        def move(e):
            if "r" in box: cv.coords(box["r"], box["x"], box["y"], e.x_root, e.y_root)
        def up(e):
            x0, y0 = min(box["x"], e.x_root), min(box["y"], e.y_root)
            w, h = abs(e.x_root - box["x"]), abs(e.y_root - box["y"])
            if w > 40 and h > 30:
                self.region = (x0, y0, w, h)
                self.status.set("已框选 %dx%d @ (%d,%d)" % (w, h, x0, y0))
            sel.destroy(); self.root.deiconify()
        cv.bind("<ButtonPress-1>", down); cv.bind("<B1-Motion>", move); cv.bind("<ButtonRelease-1>", up)
        sel.bind("<Escape>", lambda e: (sel.destroy(), self.root.deiconify()))

    # ---- 识别 ----
    def capture(self):
        if not self.region:
            self.status.set("先按 F7 框选拍卖会对话区域"); return
        x, y, w, h = self.region
        try:
            raw = grab(x, y, w, h)
            lines = ocr_bgra(raw, w, h)
        except Exception as e:
            self.status.set("OCR 失败：%s" % e); return
        self.last = lines
        self.txt.delete("1.0", "end")
        for t, *_ in lines:
            self.txt.insert("end", norm(t) + "\n")
        topic, want, mine, q, _ = parse(lines)
        if topic: self.v_topic.set(topic)
        if want: self.v_want.set(want)
        if mine: self.v_mine.set(mine)
        if q: self.v_q.set(q)
        self.status.set("识别 %d 行 · 已匹配" % len(lines))
        self.regen()

    def regen(self):
        item = self.v_mine.get().strip() or self.v_want.get().strip()
        fields = (self.v_topic.get(), self.v_want.get(), self.v_mine.get(), self.v_q.get())
        body, e = gen(item, fields, self.seed)
        self.seed += 1
        self.out.delete("1.0", "end"); self.out.insert("end", body)
        self.v_src.set("来源：%s／%s · %s · %s" % (e["game"], e["name"], e["kind"], e["src"][:40]))

    def fill(self):
        s = self.out.get("1.0", "end").strip()
        if not s: return
        paste_text(s)
        self.status.set("已填入（剪贴板粘贴）")

    def copy(self):
        s = self.out.get("1.0", "end").strip()
        self.root.clipboard_clear(); self.root.clipboard_append(s)
        self.status.set("已复制")

    # ---- 热键 ----
    def _hotkeys(self):
        mod, keys = 0, {0xB8: "f8", 0xB9: "f9", 0xBA: "f10", 0xB7: "f7"}  # F7..F10
        for vk, name in keys.items():
            user32.RegisterHotKey(None, vk, mod, vk)
        def loop():
            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0):
                if msg.message == 0x0312:
                    self.q.put(keys.get(msg.wParam, ""))
        threading.Thread(target=loop, daemon=True).start()

    def _pump(self):
        try:
            while True:
                k = self.q.get_nowait()
                if k == "f7": self.choose_region()
                elif k == "f8": self.capture()
                elif k == "f10": self.regen()
                elif k == "f9": self.fill()
        except queue.Empty:
            pass
        self.root.after(90, self._pump)

    def run(self):
        self.root.mainloop()

def selftest(png):
    from PIL import Image
    im = Image.open(png).convert("RGBA")
    w, h = im.size
    a = bytearray(im.tobytes())
    a[0::4], a[2::4] = a[2::4], a[0::4]
    lines = ocr_bgra(bytes(a), w, h)
    for t, *_ in lines: print("OCR:", norm(t))
    topic, want, mine, q, _ = parse(lines)
    print("TOPIC:", topic, "| WANT:", want, "| MINE:", mine, "| Q:", q)
    body, e = gen(mine or want, (topic, want, mine, q), 0)
    print("BIBLE:", e["game"], e["name"], e["kind"])
    print("OUT:", body)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest")
    a = ap.parse_args()
    if a.selftest:
        selftest(a.selftest)
    else:
        App().run()
