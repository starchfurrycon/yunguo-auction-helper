# -*- coding: utf-8 -*-
import ctypes, threading, time
from ctypes import wintypes
u = ctypes.windll.user32
k = ctypes.windll.kernel32
u.SetWindowsHookExW.restype = ctypes.c_void_p
u.SetWindowsHookExW.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD]
u.CallNextHookEx.restype = ctypes.c_void_p
u.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, ctypes.c_void_p]
k.GetModuleHandleW.restype = ctypes.c_void_p
k.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
WH_KEYBOARD_LL, WM_KEYDOWN = 13, 0x0100
class KBD(ctypes.Structure):
    _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_void_p)]
PROC = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_int, wintypes.WPARAM, ctypes.POINTER(KBD))
hits = []
ready = threading.Event()
def worker():
    mod = k.GetModuleHandleW(None)
    def cb(nCode, wParam, kb):
        try:
            if nCode == 0 and wParam == WM_KEYDOWN:
                hits.append(kb.contents.vkCode)
        except Exception:
            pass
        return u.CallNextHookEx(None, nCode, wParam, ctypes.cast(kb, ctypes.c_void_p))
    p = PROC(cb)
    h = u.SetWindowsHookExW(WH_KEYBOARD_LL, p, mod, 0)
    print("hook:", h, "mod:", mod, "err:", ctypes.get_last_error(), flush=True)
    ready.set()
    msg = wintypes.MSG()
    while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        u.TranslateMessage(ctypes.byref(msg)); u.DispatchMessageW(ctypes.byref(msg))
threading.Thread(target=worker, daemon=True).start()
ready.wait(2)
time.sleep(0.3)
u.keybd_event(0x56, 0, 0, 0); u.keybd_event(0x56, 0, 2, 0)
time.sleep(0.8)
print("HITS:", hits, flush=True)
