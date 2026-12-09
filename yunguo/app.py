# -*- coding: utf-8 -*-
"""云果拍卖助手 — 星布谷地「梗力收购」圣经连发
话题只用来挑圣经；一条圣经按原文逐句发完，自动接下一条；句中只把名词换成物品名。
不截图、不识别、不联网、不写盘。
"""
import re, sys, json, time, random, queue, ctypes, argparse
from ctypes import wintypes

APP, VER = "云果拍卖助手", "5.1.0"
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

def _set_once(text):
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
        _set_once(text)
        time.sleep(0.02)
        if get_clip() == text:
            return True
    return False

# ---------------- 文本处理 ----------------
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
    out = []
    for seg in parts:
        while len(seg) > limit:
            out.append(seg[:limit])
            seg = seg[limit:]
        if seg.strip():
            out.append(seg.strip().rstrip("，、；：,;:"))
    return [x for x in out if 4 <= len(x)]

# 名词替换表：只在读得顺的地方把名词换成物品（每条圣经最多一处）
SWAP = {
    "麻辣火锅店": ("麻辣火锅店", "{物品}"),
    "火锅街": ("火锅店", "{物品}"),
    "椅子能坐": ("椅子", "{物品}"),
    "一粒麦子": ("麦子", "{物品}"),
    "黑卡": ("黑卡", "{物品}"),
    "蟑螂": ("蟑螂", "{物品}"),
    "痒痒鼠": ("痒痒鼠", "{物品}"),
    "酸酸乳": ("酸酸乳", "{物品}"),
    "官帽椅": ("官帽椅", "{物品}"),
    "蘑菇": ("金针菇", "{物品}"),
    "娜洛": ("咖啡", "{物品}"),
    "厕纸": ("厕纸", "{物品}"),
    "长夏": ("长夏", "{物品}"),
    "服务器": ("服务器", "{物品}"),
    "水晶": ("水晶", "{物品}"),
    "补偿": ("补偿", "{物品}"),
    "停运": ("游戏", "{物品}"),
    "停止运营": ("游戏", "{物品}"),
    "月亮": ("月亮", "{物品}"),
    "石头": ("石头", "{物品}"),
}

def apply_swap(text, name, item, unit):
    for key, (old, slot) in SWAP.items():
        if key in (name or "") and old in text:
            rep = slot.replace("{物品}", item).replace("{量}", unit)
            return text.replace(old, rep)
    return text

# ---------------- 排序与播放 ----------------
# 话题联想：把玩家的口语话题翻成可能命中的标签词
HINTS = [
    (("惊心动魄", "刺激", "紧张", "心跳", "恐怖", "惊悚", "吓人"), ["悬疑", "智斗", "心跳", "恐怖", "汗"]),
    (("辣", "香", "火锅", "麻"), ["火锅", "辣", "麻", "香"]),
    (("甜", "果", "菠萝", "苹果", "桃"), ["果", "桃", "水果", "甜"]),
    (("跑", "离开", "跑路", "停运", "关服"), ["跑路", "停运", "停服", "离开"]),
    (("钱", "贵", "便宜", "氪"), ["钱", "补偿", "648", "黑卡"]),
    (("旧", "老", "破烂"), ["旧", "老", "破"]),
    (("稀有", "少见", "独一"), ["稀有", "概率", "保底"]),
]

def topic_hints(topic):
    out = []
    for trig, words in HINTS:
        if any(w in topic for w in trig):
            out.extend(words)
    return out

def has_slot(e, item):
    """这条圣经里是否有名词能被物品名替换"""
    for key, (old, _slot) in SWAP.items():
        if key in (e.get("name") or "") and old in e.get("text", ""):
            return True
    return False

KIND_W = {"社区圣经": 3, "黑稿金句": 2, "游戏内典籍": 1, "典籍": 1,
          "官方文案": 0, "事实": 0, "黑称": 0}
EXCLUDE = ("时间表", "退款", "名单", "补偿方案", "FAQ", "常见问题",
           "公告", "招募", "更新", "维护", "通知", "说明", "指引")
GOOD_KIND = {"社区圣经", "黑稿金句", "游戏内典籍", "典籍", "黑称"}
KEEP_NAME = ("火锅", "跑路", "致所有指挥官", "策划小A", "一万黑卡", "0.98", "蟑螂", "麦子")

def is_pool(e):
    name = e.get("name") or ""
    return e.get("kind") in GOOD_KIND or any(k in name for k in KEEP_NAME)

def rank(item, topic):
    item = clean_item(item)
    topic = (topic or "").strip()
    hint = topic_hints(topic)
    scored = []
    for e in ENTRIES:
        if any(x in (e.get("name") or "") for x in EXCLUDE):
            continue
        s = 0
        for t in e.get("tags", []):
            if t and t in topic: s += 6
            elif t and t in hint: s += 4
            if t and t in item: s += 2
        if e.get("name") and e["name"] in (item + topic): s += 8
        if e.get("game") and e["game"] in (item + topic): s += 10
        scored.append((s, KIND_W.get(e.get("kind", ""), 0), 1 if has_slot(e, item) else 0, e))
    scored.sort(key=lambda x: (-x[0], -x[1], -x[2]))
    return scored

def lines_of(entry, item, unit):
    text = apply_swap(entry.get("text", ""), entry.get("name", ""), item, unit)
    out = []
    for chunk in text.split("\n"):
        for piece in split_len(chunk):
            piece = sanitize(piece.strip())
            if not (4 <= len(piece) <= MAX_CHARS):
                continue
            if re.search(r"^\d{4}年|^\d{1,2}月\d{1,2}日|周[一二三四五六日]|星期|^【|^\d+\.", piece):
                continue
            if sum(c.isdigit() for c in piece) > len(piece) * 0.4:
                continue
            out.append(piece)
    return out

class Player:
    def __init__(self):
        self.order = []
        self.ei = 0
        self.lines = []
        self.li = 0
        self.count = 0
        self.item = ""
        self.unit = "个"

    def load(self, item, topic):
        self.item = clean_item(item)
        self.unit = unit_of(self.item)
        scored = rank(item, topic)
        good = [e for s, k, h, e in scored if is_pool(e)]
        head = [e for s, k, h, e in scored if s > 0 and is_pool(e)]
        rest = [e for e in good if e not in head]
        # 保证物品名能尽早出现：前 4 条里插一条带槽的
        if not any(has_slot(e, self.item) for e in head[:4]):
            for i, e in enumerate(rest):
                if has_slot(e, self.item):
                    head.insert(min(2, len(head)), e)
                    rest.pop(i)
                    break
        random.shuffle(rest)
        self.order = head + rest
        self.ei = 0
        self.lines = []
        self.li = 0
        self.count = 0
        self.seen = set()

    @staticmethod
    def _norm(s):
        return re.sub(r"[^\w]", "", s)

    def _load_entry(self):
        while self.ei < len(self.order):
            e = self.order[self.ei]
            raw = lines_of(e, self.item, self.unit)
            if len(raw) < 2:          # 单句碎片容易被别的全文覆盖，跳过
                self.ei += 1
                continue
            ls = [x for x in raw if self._norm(x) not in self.seen]
            if ls:
                self.lines, self.li = ls, 0
                return e
            self.ei += 1
        return None

    def next_line(self):
        if not self.order:
            return None, None
        if self.li >= len(self.lines):
            self.ei += 1
            e = self._load_entry()
            if not e:
                return None, None
        else:
            e = self.order[self.ei]
        if self.li >= len(self.lines):
            return None, None
        line = self.lines[self.li]
        self.seen.add(self._norm(line))
        self.li += 1
        self.count += 1
        return line, e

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
        self.player = Player()
        self.cur = ""
        self.running = False
        self.events = queue.Queue()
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
        tb.Button(bar, text="开始", bootstyle="primary", width=10,
                  command=self.start).pack(side="left")
        tb.Button(bar, text="停", bootstyle="danger-outline", width=6,
                  command=self.stop).pack(side="left", padx=8)

        card = tb.Frame(root, padding=(18, 12, 18, 0)); card.pack(fill="both", expand=True)
        self.card = tb.Text(card, height=6, wrap="char", relief="flat", borderwidth=0,
                            font=("Microsoft YaHei UI", 11), padx=12, pady=10, state="disabled")
        self.card.pack(fill="both", expand=True)
        self.card.configure(background="#f7f8fa", foreground="#2b2b2b")

        foot = tb.Frame(root, padding=(18, 10, 18, 0)); foot.pack(fill="x")
        self.v_pos = tb.StringVar(value="未开始")
        tb.Label(foot, textvariable=self.v_pos, bootstyle="secondary",
                 font=("Microsoft YaHei UI", 9)).pack(side="left")

        self.v_src = tb.StringVar(value="")
        self.v_tip = tb.StringVar(value="填物品与话题，点开始")
        bottom = tb.Frame(root, padding=(18, 2, 18, 10)); bottom.pack(fill="x")
        tb.Label(bottom, textvariable=self.v_src, bootstyle="secondary",
                 font=("Microsoft YaHei UI", 9), anchor="w").pack(fill="x")
        tb.Label(bottom, textvariable=self.v_tip, bootstyle="secondary",
                 font=("Microsoft YaHei UI", 9), anchor="w").pack(fill="x", pady=(2, 0))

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
        self.player.load(self.v_item.get(), self.v_topic.get())
        self.running = True
        self.cur = ""
        self.advance()

    def stop(self):
        self.running = False
        self.v_tip.set("已停止 · 共发 %d 句" % self.player.count)

    def advance(self):
        self._safe(self._advance)

    def _advance(self):
        line, e = self.player.next_line()
        if not line:
            self.v_tip.set("没货了，换个物品试试")
            self.running = False
            return
        self.cur = line
        set_clip(line)
        self._render(e)
        self.v_tip.set("第 %d 句已复制 · 回游戏 Ctrl+V" % self.player.count)
        self.running = True
        if self.app.state() == "normal":
            self.app.after(700, self.app.withdraw)

    def _render(self, e):
        self.card.configure(state="normal")
        self.card.delete("1.0", "end")
        self.card.insert("end", self.cur)
        self.card.configure(state="disabled")
        self.v_pos.set("第 %d 句 · %d 字 · 本段 %d/%d" % (
            self.player.count, len(self.cur), self.player.li, len(self.player.lines)))
        if e:
            self.v_src.set("《%s》%s" % (e.get("name", ""), e.get("game", "")))

    def _pump(self):
        try:
            down = bool(user32.GetAsyncKeyState(VK_V) & 0x8000) or bool(user32.GetAsyncKeyState(VK_INSERT) & 0x8000)
            ctrl = bool(user32.GetAsyncKeyState(VK_CONTROL) & 0x8000) or bool(user32.GetAsyncKeyState(VK_MENU) & 0x8000)
            if down and not self._prev_v and ctrl and self.running:
                self.events.put("paste")
            self._prev_v = down
        except Exception:
            pass
        try:
            while True:
                ev = self.events.get_nowait()
                if ev == "paste":
                    self.app.after(150, self._advance)
        except queue.Empty:
            pass
        self.app.after(45, self._pump)

    def run(self):
        self.app.mainloop()

def dump(item, topic, n=14):
    p = Player()
    p.load(item, topic)
    for i in range(n):
        line, e = p.next_line()
        if not line:
            break
        print("%2d %-3d %-22s %s" % (i + 1, len(line), (e.get("name", "")[:20]), line))
    return 0

def uitest(item, topic):
    app = App()
    app.v_item.set(item); app.v_topic.set(topic)
    res = {"ok": False}
    def p1():
        app.start(); res["l1"] = get_clip(); res["c1"] = app.cur
    def p2():
        app.advance(); res["l2"] = get_clip(); res["c2"] = app.cur
        ok = (res["l1"] == res["c1"] and res["l2"] == res["c2"]
              and res["l1"] != res["l2"] and len(res["l1"]) <= MAX_CHARS)
        print("L1 ok:", res["l1"] == res["c1"], "| L2 ok:", res["l2"] == res["c2"])
        print("L1:", res["l1"]); print("L2:", res["l2"])
        print("UITEST:", "PASS" if ok else "FAIL")
        res["ok"] = ok
        app.app.destroy()
    app.app.after(600, p1)
    app.app.after(1500, p2)
    app.app.mainloop()
    return 0 if res["ok"] else 2

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", nargs="?"); ap.add_argument("--topic", default="")
    ap.add_argument("--n", type=int, default=14); ap.add_argument("--uitest", nargs="?")
    a = ap.parse_args()
    if a.uitest is not None:
        sys.exit(uitest(a.uitest, a.topic))
    if a.dump is not None:
        sys.exit(dump(a.dump, a.topic, a.n))
    App().run()
