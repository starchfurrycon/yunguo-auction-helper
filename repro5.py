# -*- coding: utf-8 -*-
import sys, os, ctypes, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "yunguo"))
import app_build as A
u = ctypes.windll.user32

app = A.App()
log = []
orig_poll = app._poll_keys
def poll():
    v = bool(u.GetAsyncKeyState(0x56) & 0x8000)
    c = bool(u.GetAsyncKeyState(0x11) & 0x8000)
    if v or c: log.append((time.time(), v, c))
    return orig_poll()
app._poll_keys = poll

def step2():
    u.keybd_event(0x11, 0, 0, 0); u.keybd_event(0x56, 0, 0, 0)
    log.append(("after-down", bool(u.GetAsyncKeyState(0x56) & 0x8000), bool(u.GetAsyncKeyState(0x11) & 0x8000)))
    time.sleep(0.08)
    u.keybd_event(0x56, 0, 2, 0); u.keybd_event(0x11, 0, 2, 0)

def step3():
    print("POLL_LOG:", log[:8])
    print("EVENTS:", list(app.events.queue))
    print("idx", app.idx)
    app.app.destroy()

app.app.after(600, lambda: app.go())
app.app.after(1500, step2)
app.app.after(2600, step3)
app.app.mainloop()
