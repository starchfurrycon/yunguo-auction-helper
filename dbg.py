# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "yunguo"))
import app_build as A
app = A.App()
def check():
    print("tip value:", repr(app.v_tip.get()))
    print("src value:", repr(app.v_src.get()))
    kids = app.app.winfo_children()
    for k in kids:
        print(" child", k.winfo_class(), k.winfo_ismapped(), k.winfo_height())
        for kk in k.winfo_children():
            try:
                print("    -", kk.winfo_class(), kk.winfo_ismapped(), kk.winfo_height(),
                      repr(kk.cget("text") if kk.winfo_class()=="TLabel" else ""))
            except Exception:
                pass
    app.app.destroy()
app.app.after(900, check)
app.app.mainloop()
