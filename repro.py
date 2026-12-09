# -*- coding: utf-8 -*-
import sys, os, traceback, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "yunguo"))
import app_build as A

app = A.App()
app.v_item.set("辣椒")
app.v_topic.set("狂暴的辣味")

def run():
    try:
        app.go()
        print("GO_OK lines=", len(app.lines), "idx=", app.idx)
        print("clip0=", app.lines[0][:30])
    except Exception:
        print("GO_FAIL")
        traceback.print_exc()
    app.root.after(1500, app.root.destroy)

app.root.after(700, run)
app.root.mainloop()
print("DONE")
