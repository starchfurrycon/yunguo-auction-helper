"""A single Tk event loop owns the queue, pending write and paste detector."""
import random
from . import winclip


class Deck:
    def __init__(self, stories):
        self.stories = list(stories)
        self.index = self.row = self.count = 0

    @property
    def story(self):
        return self.stories[self.index]

    @property
    def line(self):
        return self.story.lines[self.row]

    def next(self, skip=False):
        if not skip and self.row + 1 < len(self.story.lines):
            self.row += 1
            return
        previous = self.story
        self.row = 0
        self.index += 1
        if self.index == len(self.stories):
            random.shuffle(self.stories)
            if len(self.stories) > 1 and self.stories[0] == previous:
                self.stories[0], self.stories[1] = self.stories[1], self.stories[0]
            self.index = 0


def paste_edge(before, now):
    if now.alt or now.win:
        return False
    return ((now.v and not before.v and now.ctrl and not now.shift) or
            (now.insert and not before.insert and now.shift and not now.ctrl))


class Session:
    POLL_MS = 12
    PASTE_MS = 180
    RETRIES = 12

    def __init__(self, root, notify, clip=winclip):
        self.root, self.notify, self.clip = root, notify, clip
        self.deck = None
        self.running = False
        self.pending = self.poll = self.seq = None

    def stop(self, message="已停止，剪贴板保留最后一句。"):
        for job in (self.pending, self.poll):
            if job is not None:
                self.root.after_cancel(job)
        self.pending = self.poll = self.seq = None
        self.running = False
        self.notify(message)

    def move(self, skip=False):
        if self.pending is not None:
            return
        self.deck.next(skip)
        if self.running:
            self._write(self.seq)
        else:
            self.notify("预览中，点击「开始连发」复制当前句。")

    def copy(self, auto=False):
        if self.pending is not None:
            return
        if auto:
            self.running = True
        self._write(self.seq if self.seq is not None else self.clip.sequence())

    def _write(self, expected, tries=0):
        self.pending = None
        try:
            seq = self.clip.write(self.root.winfo_id(), self.deck.line, expected)
        except winclip.ClipboardChanged:
            self.stop("剪贴板已变更，连发已暂停。点击开始可从当前句继续。")
            return
        except OSError:
            self.stop("复制失败，请检查剪贴板后重试当前句。")
            return
        if seq is None:
            if tries >= self.RETRIES:
                self.stop("剪贴板忙，未复制。请稍后重试当前句。")
                return
            self.pending = self.root.after(40, self._write, expected, tries + 1)
            self.notify("剪贴板忙，正在重试…")
            return
        if self.running:
            self.seq = seq
            self.deck.count += 1
            if self.poll is None:
                self.before = self.clip.sample()
                self.poll = self.root.after(self.POLL_MS, self._tick)
            self.notify(f"已备好第 {self.deck.count} 句，回游戏按 Ctrl+V 粘贴。")
        else:
            self.notify("已复制本句。单句复制不会自动换句。")

    def _tick(self):
        self.poll = None
        if not self.running:
            return
        if self.clip.sequence() != self.seq:
            self.stop("检测到新的剪贴板内容，已停止连发。")
            return
        now = self.clip.sample()
        if self.pending is None and paste_edge(self.before, now) and self.clip.outside_app():
            self.pending = self.root.after(self.PASTE_MS, self._after_paste)
        self.before = now
        self.poll = self.root.after(self.POLL_MS, self._tick)

    def _after_paste(self):
        self.pending = None
        if self.running:
            self.move()
