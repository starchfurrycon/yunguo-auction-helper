# -*- coding: utf-8 -*-
import sys, os, ctypes
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "yunguo"))
import app_build as A

app = A.App()
app.v_item.set("辣椒")
app.v_topic.set("狂暴的辣味")
res = {}

def step1():
    app.go()
    res["l1"] = A.get_clip()
    u = ctypes.windll.user32
    u.keybd_event(0x11, 0, 0, 0); u.keybd_event(0x56, 0, 0, 0)
    u.keybd_event(0x56, 0, 2, 0); u.keybd_event(0x11, 0, 2, 0)

def step2():
    res["l2"] = A.get_clip()
    print("L1:", (res.get("l1") or "")[:24])
    print("L2:", (res.get("l2") or "")[:24])
    print("ADVANCED:", res.get("l1") != res.get("l2"))
    app.app.destroy()

app.app.after(900, step1)
app.app.after(2200, step2)
app.app.mainloop()
print("GUI_OK")
