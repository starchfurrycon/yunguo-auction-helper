# -*- coding: utf-8 -*-
import sys, os, ctypes, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "yunguo"))
import app_build as A

app = A.App()
print("HH:", app._hh, "ERR:", ctypes.get_last_error())
seen = {"n": 0}
orig = app.events.put
def spy(x, *a, **k):
    seen["n"] += 1
    print("EVENT:", x)
    return orig(x, *a, **k)
app.events.put = spy

def step1():
    u = ctypes.windll.user32
    print("sending ctrl+v")
    u.keybd_event(0x11, 0, 0, 0); u.keybd_event(0x56, 0, 0, 0)
    u.keybd_event(0x56, 0, 2, 0); u.keybd_event(0x11, 0, 2, 0)

def step2():
    print("EVENTS_SEEN:", seen["n"])
    app.app.destroy()

app.app.after(800, step1)
app.app.after(2500, step2)
app.app.mainloop()
print("DONE")
