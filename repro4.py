# -*- coding: utf-8 -*-
import sys, os, ctypes, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "yunguo"))
import app_build as A

app = A.App()
app.v_item.set("辣椒"); app.v_topic.set("狂暴的辣味")
out = {}

def step1():
    app.go()
    out["expect0"] = app.lines[0]
    out["expect1"] = app.lines[1]

def step2():
    out["l1"] = A.get_clip()
    u = ctypes.windll.user32
    u.keybd_event(0x11, 0, 0, 0); u.keybd_event(0x56, 0, 0, 0)
    time.sleep(0.05)
    u.keybd_event(0x56, 0, 2, 0); u.keybd_event(0x11, 0, 2, 0)

def step3():
    out["l2"] = A.get_clip()
    print("L1 ok:", out["l1"] == out["expect0"])
    print("L2 ok:", out["l2"] == out["expect1"])
    print("L2 head:", out["l2"][:20])
    print("idx:", app.idx, "/", len(app.lines))
    app.app.destroy()

app.app.after(700, step1)
app.app.after(1600, step2)
app.app.after(2800, step3)
app.app.mainloop()
