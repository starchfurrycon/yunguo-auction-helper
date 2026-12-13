"""云果拍卖助手 — preview long-form stories, copy one line per paste."""
import argparse
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk

from yunguo import winclip
from yunguo.copybook import compose, units
from yunguo.session import Deck, Session

APP = "云果拍卖助手"
VERSION = "9.0.0"
BG, CARD, INK, MUTED = "#faf7f1", "#ffffff", "#352d2a", "#746861"
ACCENT, DARK, TINT, EDGE = "#aa4320", "#893215", "#ffecdc", "#e7dcd1"
TEAL = "#186955"
FACE = "Microsoft YaHei UI"
SAMPLES = ("孤独的辣椒", "令人安心的螃蟹", "流行的菠萝")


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
        self.subject = tk.StringVar()
        self.shown = None
        self.pin, self.minimize = tk.BooleanVar(), tk.BooleanVar()
        self.preview_job = None
        self.minimize_once = False
        self._styles()
        self._build()
        self.render("填写完整题面，或选一个示例试试。")
        self.subject.trace_add("write", self._changed)
        root.report_callback_exception = self._error
        root.update_idletasks()
        width, height = self.px(664), root.winfo_reqheight()
        x = max(0, (root.winfo_screenwidth() - width) // 2)
        y = max(0, (root.winfo_screenheight() - height - self.px(40)) // 2)
        root.geometry(f"{width}x{height}+{x}+{y}")
        root.minsize(width, height)
        self.entry.focus_set()

    def px(self, n):
        return round(self.scale * n)

    def _styles(self):
        s, p = ttk.Style(), self.px
        s.theme_use("clam")
        s.configure("TEntry", padding=p(8), font=(FACE, 11), foreground=INK,
                    lightcolor=CARD, darkcolor=CARD, bordercolor=EDGE, fieldbackground=CARD)
        s.map("TEntry", bordercolor=[("focus", ACCENT)], fieldbackground=[("disabled", BG)])
        s.configure("TCombobox", padding=p(5), arrowsize=p(15), arrowcolor=ACCENT,
                    bordercolor=EDGE, background=BG, darkcolor=BG, lightcolor=BG)
        s.map("TCombobox", fieldbackground=[("readonly", BG)],
              selectbackground=[("readonly", BG)], selectforeground=[("readonly", DARK)])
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
        self._label(form, "游戏题面", bold=True).pack(side="left", padx=(0, p(12)))
        self.entry = ttk.Entry(form, textvariable=self.subject, font=(FACE, 11))
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda _: self.start())

        card = tk.Frame(body, bg=CARD, highlightbackground=EDGE, highlightthickness=1,
                        padx=p(12), pady=p(10))
        card.pack(fill="both", expand=True)
        bar = tk.Frame(card, bg=CARD)
        bar.pack(fill="x", padx=p(4), pady=(0, p(6)))
        self.picker = ttk.Combobox(bar, state="disabled", font=(FACE, 10), width=25,
                                   justify="left", takefocus=True)
        self.picker.set("选择长篇")
        self.picker.pack(side="left")
        self.picker.bind("<<ComboboxSelected>>", self._choose)
        self.swap = ttk.Button(bar, text="换一篇", style="Swap.TButton", width=6,
                               command=lambda: self.session.move(skip=True))
        self.swap.pack(side="right")
        self.counter = self._label(bar, "", 9, MUTED)
        self.counter.pack(side="right", padx=p(9))

        height = min(p(325), max(p(170), root.winfo_screenheight() - p(428)))
        self.stage = stage = tk.Frame(card, bg=CARD, height=height)
        stage.pack(fill="both", expand=True)
        stage.pack_propagate(False)
        self.reader = tk.Text(stage, wrap="char", font=(FACE, 11), relief="flat",
                              state="disabled", bg=CARD, fg=INK, highlightthickness=0,
                              spacing1=p(7), spacing2=p(2), spacing3=p(7), padx=p(6),
                              exportselection=False, cursor="hand2", takefocus=False)
        scroll = ttk.Scrollbar(stage, orient="vertical", command=self.reader.yview)
        self.reader.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.reader.pack(fill="both", expand=True, side="left")
        self.reader.tag_configure("number", foreground=MUTED, font=(FACE, 9))
        self.reader.tag_configure("line", background=TINT, foreground=DARK)
        self.reader.tag_configure("indent", lmargin1=p(7), lmargin2=p(38))
        self.reader.bind("<Button-1>", self._pick_line)
        self.empty = tk.Frame(stage, bg=CARD)
        self._label(self.empty, "今天拍点什么？", 14, bold=True).pack(pady=(max(p(10), height // 2 - p(74)), p(7)))
        self._label(self.empty, "把整句填进题面栏，或试试下面三个例子。", 10, MUTED).pack()
        examples = tk.Frame(self.empty, bg=CARD)
        examples.pack(pady=p(22))
        for sample in SAMPLES:
            ttk.Button(examples, text=sample, style="Swap.TButton", width=-8,
                       command=lambda s=sample: self.example(s)).pack(side="left", padx=p(5))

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

    def example(self, sample):
        self.subject.set(sample)
        self.preview()

    def _choose(self, _):
        deck = self.session.deck
        index = self.picker.current()
        if deck and not self.session.running and index >= 0:
            deck.index, deck.row = index, 0
            self.render("已切换故事。点击任意一句，可从那里开始。")

    def _pick_line(self, event):
        row = int(self.reader.index(f"@{event.x},{event.y}").split(".")[0]) - 1
        deck = self.session.deck
        if deck and 0 <= row < len(deck.story.lines):
            self.select(row)
        return "break"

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
            self.session.deck = Deck(compose(self.subject.get()))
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
        self.entry.configure(state="disabled" if running else "normal")
        for button in (self.swap, self.next_btn, self.single):
            button.configure(state="normal" if deck and not busy else "disabled")
        self.picker.configure(state="readonly" if deck and not running and not busy else "disabled")
        if not deck:
            self.empty.place(x=0, y=0, relwidth=1, relheight=1)
            self.empty.lift()
            self.picker.set("选择长篇")
            self.counter.configure(text="")
            self.shown = None
            return
        self.empty.place_forget()
        reader = self.reader
        story = deck.story
        if self.shown is not story:
            self.picker.configure(values=[s.title for s in deck.stories])
            self.picker.current(deck.index)
            reader.configure(state="normal")
            reader.delete("1.0", "end")
            for i, text in enumerate(story.lines):
                if i:
                    reader.insert("end", "\n")
                reader.insert("end", f"{i + 1:02}   ", "number")
                reader.insert("end", text)
            reader.tag_add("indent", "1.0", "end")
            reader.configure(state="disabled")
            reader.yview_moveto(0)
            self.shown = story
        n = deck.row + 1
        total = sum(map(len, story.lines))
        self.counter.configure(text=f"{total} 字   第 {n}/{len(story.lines)} 句   {units(deck.line)}/40")
        reader.tag_remove("line", "1.0", "end")
        reader.tag_add("line", f"{n}.0", f"{n}.end+1c")
        reader.configure(cursor="arrow" if running or busy else "hand2")
        reader.see(f"{n}.end")
        if running and not busy and self.minimize_once:
            self.minimize_once = False
            self.root.iconify()
        if not running:
            self.minimize_once = False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dump", metavar="ITEM")
    parser.add_argument("--topic", default="")
    parser.add_argument("--n", type=int, help="number of lines (default: whole first story)")
    args = parser.parse_args()
    if args.dump is not None:
        try:
            name = f"{args.topic.removesuffix('的')}的{args.dump}" if args.topic else args.dump
            deck = Deck(compose(name))
        except ValueError as err:
            parser.error(str(err))
        for _ in range(args.n if args.n is not None else len(deck.story.lines)):
            print(deck.line)
            deck.next()
    else:
        App().root.mainloop()


if __name__ == "__main__":
    main()
