# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "yunguo"))
import app_build as A
app = A.App()
app.v_item.set("辣椒"); app.v_topic.set("狂暴的辣味")
def p1():
    app.go()
    c = A.get_clip()
    print("lines0:", repr(app.lines[0][:30]))
    print("clip  :", repr(c[:30]))
    print("setret:", A.set_clip("TEST123"), "->", repr(A.get_clip()[:20]))
    app.app.destroy()
app.app.after(600, p1)
app.app.mainloop()
