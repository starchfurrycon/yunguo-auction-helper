"""Windows clipboard writes and passive paste-key sampling on the GUI thread."""
import ctypes as c
from ctypes import wintypes as w
import os
from typing import NamedTuple

user = c.WinDLL("user32", use_last_error=True)
kernel = c.WinDLL("kernel32", use_last_error=True)


def _bind(lib, name, result, *args):
    func = getattr(lib, name)
    func.argtypes, func.restype = args, result
    return func


_open = _bind(user, "OpenClipboard", w.BOOL, w.HWND)
_close = _bind(user, "CloseClipboard", w.BOOL)
_owner = _bind(user, "GetClipboardOwner", w.HWND)
_empty = _bind(user, "EmptyClipboard", w.BOOL)
_set = _bind(user, "SetClipboardData", w.HANDLE, w.UINT, w.HANDLE)
sequence = _bind(user, "GetClipboardSequenceNumber", w.DWORD)
_alloc = _bind(kernel, "GlobalAlloc", w.HANDLE, w.UINT, c.c_size_t)
_lock = _bind(kernel, "GlobalLock", c.c_void_p, w.HANDLE)
_unlock = _bind(kernel, "GlobalUnlock", w.BOOL, w.HANDLE)
_free = _bind(kernel, "GlobalFree", w.HANDLE, w.HANDLE)
_key = _bind(user, "GetAsyncKeyState", c.c_short, c.c_int)
_foreground = _bind(user, "GetForegroundWindow", w.HWND)
_process = _bind(user, "GetWindowThreadProcessId", w.DWORD, w.HWND, c.POINTER(w.DWORD))
_dpi_aware = _bind(user, "SetProcessDPIAware", w.BOOL)

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 2


class ClipboardChanged(Exception):
    """Another program replaced our line. Never overwrite its content."""


def write(hwnd, text, expected=None):
    """Return new sequence or None for contention. Check again *inside* the lock."""
    if not _open(hwnd):
        return None
    handle = None
    try:
        if expected is not None and sequence() != expected:
            raise ClipboardChanged
        data = (text + "\0").encode("utf-16-le")
        handle = _alloc(GMEM_MOVEABLE, len(data))
        if not handle:
            raise c.WinError(c.get_last_error())
        address = _lock(handle)
        if not address:
            raise c.WinError(c.get_last_error())
        try:
            c.memmove(address, data, len(data))
        finally:
            _unlock(handle)
        if not _empty() or not _set(CF_UNICODETEXT, handle):
            raise c.WinError(c.get_last_error())
        handle = None  # Ownership passed to Windows.
    finally:
        if handle:
            _free(handle)
        _close()
    # CloseClipboard can add synthesized text formats and bump the sequence.
    # Check ownership as well, in case another application wrote on close.
    seq = sequence()
    if _owner() != hwnd:
        raise ClipboardChanged
    return seq


class Keys(NamedTuple):
    v: bool
    insert: bool
    ctrl: bool
    shift: bool
    alt: bool
    win: bool


def sample():
    return Keys(*[bool(_key(code) & 0x8000) for code in (86, 45, 17, 16, 18)],
                bool((_key(91) | _key(92)) & 0x8000))


def outside_app():
    pid = w.DWORD()
    _process(_foreground(), c.byref(pid))
    return pid.value not in (0, os.getpid())


def enable_scaling():
    _dpi_aware()
