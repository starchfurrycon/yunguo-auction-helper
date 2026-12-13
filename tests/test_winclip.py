import ctypes
import unittest
from unittest.mock import Mock, patch

from yunguo import winclip


class WriteTests(unittest.TestCase):
    def test_close_changes_sequence_and_transfers_handle(self):
        for owner in (3, 4):
            buf = ctypes.create_string_buffer(100)
            close = Mock()
            free = Mock()
            with patch.multiple(winclip,
                                _open=lambda _: True,
                                sequence=lambda: 99 if close.called else 98,
                                _alloc=lambda *args: 5,
                                _lock=lambda _: ctypes.addressof(buf),
                                _unlock=Mock(), _empty=lambda: True,
                                _set=lambda fmt, handle: handle,
                                _free=free, _close=close, _owner=lambda: owner):
                if owner == 3:
                    self.assertEqual(winclip.write(3, "螃蟹🦀", 98), 99)
                else:
                    with self.assertRaises(winclip.ClipboardChanged):
                        winclip.write(3, "螃蟹🦀", 98)
                self.assertEqual(ctypes.wstring_at(ctypes.addressof(buf)), "螃蟹🦀")
                close.assert_called_once()
                free.assert_not_called()

    def test_raced_copy_not_emptied(self):
        empty = Mock()
        close = Mock()
        with patch.multiple(winclip, _open=lambda _: True, sequence=lambda: 44,
                            _empty=empty, _close=close):
            with self.assertRaises(winclip.ClipboardChanged):
                winclip.write(1, "辣椒", 43)
            empty.assert_not_called()
            close.assert_called_once()

    def test_lock_failure_does_not_clear_or_dereference_null(self):
        empty = Mock()
        free = Mock()
        with patch.multiple(winclip, _open=lambda _: True, _alloc=lambda *a: 5,
                            _lock=lambda _: None, _empty=empty, _free=free, _close=Mock()):
            with self.assertRaises(OSError):
                winclip.write(1, "菠萝")
            empty.assert_not_called()
            free.assert_called_once_with(5)
