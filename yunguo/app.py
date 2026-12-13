"""云果拍卖助手 — preview local sketches, copy one line per paste."""
import argparse
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk

from yunguo import winclip
from yunguo.copybook import compose, units
from yunguo.session import Deck, Session

APP = "云果拍卖助手"
VERSION = "8.0.0"
BG, CARD, INK, MUTED = "#faf7f1", "#ffffff", "#352d2a", "#746861"
ACCENT, DARK, TINT, EDGE = "#aa4320", "#893215", "#ffecdc", "#e7dcd1"
TEAL = "#186955"
FACE = "Microsoft YaHei UI"
SAMPLES = (("辣椒", "孤独"), ("螃蟹", "令人安心"), ("菠萝", "流行"))


class App:
    def __init__(self, clip=winclip):
        winclip.enable_scaling()
        self.root = root = tk.Tk()
        root.title(f"{APP}  v{VERSION}")
        root.configure(bg=BG)
        root.option_add("*Font", (FACE, 10))
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<Escape>", lambda _: self.stop())
        self.scale = root.winfo_fpixels("1i") / 96
        self.session = Session(root, self.render, clip)
        self.item, self.topic = tk.StringVar(), tk.StringVar()
        self.pin, self.minimize = tk.BooleanVar(), tk.BooleanVar()
        self.preview_job = None
        self.minimize_once = False
        self._styles()
        self._build()
        self.render("填写物品，或选一个题面试试。")
        for var in (self.item, self.topic):
            var.trace_add("write", self._changed)
        root.report_callback_exception = self._error
        root.update_idletasks()
        width, height = self.px(632), root.winfo_reqheight()
        x = max(0, (root.winfo_screenwidth() - width) // 2)
        y = max(0, (root.winfo_screenheight() - height - self.px(40)) // 2)
        root.geometry(f"{width}x{height}+{x}+{y}")
        root.minsize(width, height)
        self.entries[0].focus_set()

    def px(self, n):
        return round(self.scale * n)

    def _styles(self):
        s, p = ttk.Style(), self.px
        s.theme_use("clam")
        s.configure("TEntry", padding=p(8), font=(FACE, 11), foreground=INK,
                    lightcolor=CARD, darkcolor=CARD, bordercolor=EDGE, fieldbackground=CARD)
        s.map("TEntry", bordercolor=[("focus", ACCENT)], fieldbackground=[("disabled", BG)])
        s.configure("TCheckbutton", font=(FACE, 10), background=BG, foreground=MUTED,
                    focuscolor=EDGE, indicatorbackground=CARD, bordercolor=EDGE)
        s.map("TCheckbutton", background=[("active", BG)], foreground=[("selected", ACCENT)])
        for name, bg, fg, hover in (("Main", ACCENT, CARD, DARK), ("Stop", TEAL, CARD, "#105240"),
                                    ("Quiet", CARD, INK, TINT), ("Swap", TINT, ACCENT, "#ffdec4")):
            name += ".TButton"
            s.configure(name, font=(FACE, 10, "bold"), background=bg, foreground=fg,
                        padding=(p(12), p(5 if name == "Swap.TButton" else 9)),
                        borderwidth=1, relief="flat", anchor="center", focuscolor=fg,
                        lightcolor=bg, darkcolor=bg, bordercolor=EDGE if bg == CARD else bg)
            for opt in ("background", "lightcolor", "darkcolor", "bordercolor"):
                s.map(name, **{opt: [("disabled", EDGE), ("active", hover)]})
            s.map(name, foreground=[("disabled", MUTED)])

    def _label(self, parent, text, size=10, color=INK, bold=False, **opts):
        return tk.Label(parent, text=text, bg=parent["bg"], fg=color, anchor="w",
                        font=(FACE, size, "bold" if bold else "normal"),
                        padx=0, pady=0, **opts)

    def _build(self):
        p, root = self.px, self.root
        body = tk.Frame(root, bg=BG, padx=p(22), pady=p(16))
        body.pack(fill="both", expand=True)
        header = tk.Frame(body, bg=BG)
        header.pack(fill="x")
        base = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
        avatar = tk.PhotoImage(file=base / "assets" / "avatar.png")
        self.icon = avatar.subsample(max(1, round(avatar.width() / p(50))))
        root.iconphoto(True, self.icon)
        tk.Label(header, image=self.icon, bg=BG, bd=0).pack(side="left")
        self._label(header, APP, 15, bold=True).pack(side="left", padx=p(10))
        ttk.Checkbutton(header, text="置顶", variable=self.pin, command=self._pin).pack(side="right")
        ttk.Checkbutton(header, text="开始后最小化", variable=self.minimize).pack(side="right", padx=p(14))

        form = tk.Frame(body, bg=BG)
        form.pack(fill="x", pady=(p(12), p(14)))
        self.entries = []
        for col, (name, var) in enumerate((("物品", self.item), ("话题（选填）", self.topic))):
            form.columnconfigure(col, weight=1, uniform="form")
            pad = (0, p(7)) if not col else (p(7), 0)
            self._label(form, name, bold=True).grid(row=0, column=col, sticky="w", padx=pad)
            entry = ttk.Entry(form, textvariable=var, font=(FACE, 11))
            entry.grid(row=1, column=col, sticky="ew", padx=pad, pady=(p(5), 0))
            entry.bind("<Return>", lambda _: self.start())
            self.entries.append(entry)

        card = tk.Frame(body, bg=CARD, highlightbackground=EDGE, highlightthickness=1,
                        padx=p(12), pady=p(10))
        card.pack(fill="both", expand=True)
        bar = tk.Frame(card, bg=CARD)
        bar.pack(fill="x", padx=p(4), pady=(0, p(6)))
        self.caption = self._label(bar, "", 10, ACCENT, True)
        self.caption.pack(side="left")
        self.swap = ttk.Button(bar, text="换一段", style="Swap.TButton", width=6,
                               command=lambda: self.session.move(skip=True))
        self.swap.pack(side="right")
        self.counter = self._label(bar, "", 9, MUTED)
        self.counter.pack(side="right", padx=p(12))

        # Constant row heights keep the start/stop button stationary while playing.
        self.stage = stage = tk.Frame(card, bg=CARD, height=p(220))
        stage.pack(fill="both", expand=True)
        stage.pack_propagate(False)
        self.rows = []
        for i in range(4):
            row = tk.Frame(stage, bg=CARD)
            row.pack(fill="both", expand=True)
            n = self._label(row, f"0{i + 1}", 10, MUTED, True)
            n.pack(side="left", padx=p(12))
            line = self._label(row, "", 11, wraplength=p(502), justify="left")
            line.pack(side="left", fill="both", expand=True)
            for widget in (row, n, line):
                widget.bind("<Button-1>", lambda event, index=i: self.select(index))
            self.rows.append((row, n, line))
        self.empty = tk.Frame(stage, bg=CARD)
        self._label(self.empty, "今天拍点什么？", 14, bold=True).pack(pady=(p(34), p(7)))
        self._label(self.empty, "也可以把完整题面填进物品栏，试试下面三组。", 10, MUTED).pack()
        examples = tk.Frame(self.empty, bg=CARD)
        examples.pack(pady=p(22))
        for item, topic in SAMPLES:
            ttk.Button(examples, text=f"{topic}的{item}", style="Swap.TButton", width=-8,
                       command=lambda i=item, t=topic: self.example(i, t)).pack(side="left", padx=p(5))

        self.hint = self._label(body, "", 10, MUTED, wraplength=p(582), justify="left")
        self.hint.pack(fill="x", pady=p(12))
        controls = tk.Frame(body, bg=BG)
        controls.pack(fill="x")
        controls.columnconfigure(0, weight=2)
        for col in (1, 2):
            controls.columnconfigure(col, weight=1, uniform="buttons")
        self.main = ttk.Button(controls, text="开始连发", style="Main.TButton", command=self.toggle)
        self.main.grid(row=0, column=0, sticky="ew")
        self.single = ttk.Button(controls, text="复制本句", style="Quiet.TButton", command=self.session.copy)
        self.single.grid(row=0, column=1, sticky="ew", padx=(p(10), 0))
        self.next_btn = ttk.Button(controls, text="下一句", style="Quiet.TButton", command=self.session.move)
        self.next_btn.grid(row=0, column=2, sticky="ew", padx=(p(10), 0))

    def _pin(self):
        self.root.attributes("-topmost", self.pin.get())

    def _error(self, kind, exc, tb):
        self.session.stop("操作未完成，已停止连发。请重新选择题面或重试。")
        if sys.stderr:
            import traceback
            traceback.print_exception(kind, exc, tb)

    def example(self, item, topic):
        self.item.set(item)
        self.topic.set(topic)
        self.preview()

    def _changed(self, *_):
        if self.preview_job is not None:
            self.root.after_cancel(self.preview_job)
        self.session.deck = None
        self.session.stop("正在准备预览…")
        self.preview_job = self.root.after(100, self.preview)

    def preview(self):
        if self.preview_job is not None:
            self.root.after_cancel(self.preview_job)
            self.preview_job = None
        try:
            self.session.deck = Deck(compose(self.item.get(), self.topic.get()))
        except ValueError as ex:
            self.session.deck = None
            self.render(str(ex))
            return
        self.render("点击任一句选作开头。开始后，在游戏里按 Ctrl+V 粘贴并换句。")

    def select(self, index):
        if self.session.deck and not self.session.running and self.session.pending is None:
            self.session.deck.row = index
            self.render("已选第 %d 句。可以单独复制，也可以从这里开始连发。" % (index + 1))

    def toggle(self):
        if self.session.running:
            self.stop()
        else:
            self.start()

    def start(self):
        if self.session.running:
            return
        if self.session.deck is None:
            self.preview()
        if self.session.deck:
            self.minimize_once = self.minimize.get()
            self.session.deck.count = 0
            self.session.copy(auto=True)

    def stop(self):
        if self.session.running or self.session.pending is not None:
            self.session.stop()

    def close(self):
        self.stop()
        self.root.destroy()

    def render(self, message):
        session = self.session
        deck, running = session.deck, session.running
        busy = session.pending is not None
        self.hint.configure(text=message, fg=TEAL if running else MUTED)
        self.main.configure(text="停止连发" if running else "开始连发",
                            style="Stop.TButton" if running else "Main.TButton",
                            state="normal" if running or (deck and not busy) else "disabled")
        for entry in self.entries:
            entry.configure(state="disabled" if running else "normal")
        for button in (self.swap, self.next_btn, self.single):
            button.configure(state="normal" if deck and not busy else "disabled")
        if not deck:
            self.empty.place(x=0, y=0, relwidth=1, relheight=1)
            self.empty.lift()
            self.caption.configure(text="整段预览")
            self.counter.configure(text="")
            return
        self.empty.place_forget()
        self.caption.configure(text=deck.story.title)
        self.counter.configure(text=f"第 {deck.index + 1}/{len(deck.stories)} 段    {units(deck.line)}/40")
        for i, (row, n, label) in enumerate(self.rows):
            selected = i == deck.row
            bg = TINT if selected else CARD
            cursor = "" if running or busy else "hand2"
            row.configure(bg=bg, cursor=cursor)
            n.configure(bg=bg, cursor=cursor, fg=ACCENT if selected else MUTED)
            label.configure(text=deck.story.lines[i], bg=bg, cursor=cursor, fg=DARK if selected else INK)
        if running and not busy and self.minimize_once:
            self.minimize_once = False
            self.root.iconify()
        if not running:
            self.minimize_once = False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dump", metavar="ITEM")
    parser.add_argument("--topic", default="")
    parser.add_argument("--n", type=int, default=12)
    args = parser.parse_args()
    if args.dump is not None:
        try:
            deck = Deck(compose(args.dump, args.topic, shuffle=False))
        except ValueError as err:
            parser.error(str(err))
        for _ in range(args.n):
            print(deck.story.title, deck.line)
            deck.next()
    else:
        App().root.mainloop()


if __name__ == "__main__":
    main()
