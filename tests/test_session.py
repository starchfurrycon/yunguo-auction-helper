import unittest

from yunguo import winclip
from yunguo.copybook import compose
from yunguo.session import Deck, Session, paste_edge

UP = winclip.Keys(False, False, False, False, False, False)
PASTE = UP._replace(ctrl=True, v=True)


class Clock:
    def __init__(self):
        self.time = self.serial = 0
        self.jobs = {}

    def after(self, delay, fn, *args):
        self.serial += 1
        self.jobs[self.serial] = (self.time + delay, fn, args)
        return self.serial

    def after_cancel(self, key):
        self.jobs.pop(key, None)

    def advance(self, ms):
        end = self.time + ms
        while self.jobs:
            key = min(self.jobs, key=lambda k: self.jobs[k][0])
            if self.jobs[key][0] > end:
                break
            self.time, fn, args = self.jobs.pop(key)
            fn(*args)
        self.time = end

    def winfo_id(self):
        return 1


class Clip:
    seq = busy = 0
    keys = UP
    external = True
    text = None

    def sequence(self):
        return self.seq

    def sample(self):
        return self.keys

    def outside_app(self):
        return self.external

    def write(self, hwnd, line, expected):
        if expected != self.seq:
            raise winclip.ClipboardChanged
        if self.busy > 0:
            self.busy -= 1
            return None
        self.text = line
        self.seq += 1
        return self.seq


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.clip = Clip()
        self.messages = []
        self.s = Session(self.clock, self.messages.append, self.clip)
        self.s.deck = Deck(compose("令人安心的螃蟹"))

    def test_shortcuts(self):
        self.assertTrue(paste_edge(UP, PASTE))
        self.assertTrue(paste_edge(UP, UP._replace(shift=True, insert=True)))
        for keys in (UP._replace(ctrl=True, insert=True), UP._replace(alt=True, v=True),
                     PASTE._replace(alt=True), PASTE._replace(win=True), PASTE._replace(shift=True)):
            self.assertFalse(paste_edge(UP, keys))
        self.assertFalse(paste_edge(PASTE, PASTE))

    def test_hold_delay_and_restart(self):
        self.s.copy(auto=True)
        first = self.clip.text
        self.clip.keys = PASTE
        self.clock.advance(150)
        self.assertEqual(self.clip.text, first)
        self.clock.advance(1000)
        self.assertEqual(self.s.deck.count, 2)
        self.assertNotEqual(self.clip.text, first)
        self.s.stop()
        self.assertEqual(self.clock.jobs, {})
        self.s.copy(auto=True)
        self.clock.advance(500)
        self.assertEqual(self.s.deck.count, 3)

    def test_stop_cancels_queued_paste(self):
        self.s.copy(auto=True)
        self.clip.keys = PASTE
        self.clock.advance(60)
        self.assertIsNotNone(self.s.pending)
        self.s.stop()
        self.clock.advance(500)
        self.assertEqual(self.clip.seq, 1)
        self.assertFalse(self.s.running)

    def test_external_copy(self):
        self.s.copy(auto=True)
        self.clip.keys = PASTE
        self.clock.advance(60)
        self.clip.seq += 1
        self.clip.text = "other"
        self.clock.advance(500)
        self.assertEqual(self.clip.text, "other")
        self.assertFalse(self.s.running)
        self.assertFalse(self.clock.jobs)

    def test_contention(self):
        self.clip.busy = 3
        self.s.copy(auto=True)
        self.assertEqual(self.s.deck.count, 0)
        self.clock.advance(150)
        self.assertEqual(self.clip.text, self.s.deck.line)
        self.assertEqual(self.s.deck.count, 1)
        self.clip.busy = 99
        self.s.move()
        pending = self.s.deck.line
        self.clock.advance(700)
        self.assertFalse(self.s.running)
        self.assertFalse(self.clock.jobs)
        self.assertEqual(self.s.deck.line, pending)
        self.clip.busy = 0
        self.s.copy(auto=True)
        self.assertEqual(self.clip.text, pending)

    def test_change_during_retry(self):
        self.clip.busy = 1
        self.s.copy(auto=True)
        self.clip.seq += 1
        self.clock.advance(100)
        self.assertFalse(self.s.running)
        self.assertEqual(self.clip.seq, 1)

    def test_in_app_and_manual_copy(self):
        self.s.copy()
        self.s.move()
        self.clock.advance(500)
        self.assertEqual(self.clip.seq, 1)
        self.assertNotEqual(self.clip.text, self.s.deck.line)
        self.s.copy(auto=True)
        self.clip.external = False
        self.clip.keys = PASTE
        self.clock.advance(500)
        self.assertEqual(self.clip.seq, 2)

    def test_continuous_paste_over_three_rounds(self):
        self.s.copy(auto=True)
        deck = self.s.deck
        seen = set()
        length = sum(len(story.lines) for story in deck.stories)
        for index in range(length * 3):
            self.assertEqual(self.clip.text, deck.line)
            seen.add(deck.story)
            if index % length == length - 1:
                self.assertEqual(len(seen), len(deck.stories))
                seen.clear()
            before = self.clip.text
            self.clip.keys = PASTE
            self.clock.advance(50)
            self.clip.keys = UP
            self.clock.advance(230)
            self.assertNotEqual(self.clip.text, before)
        self.assertEqual(deck.count, length * 3 + 1)
