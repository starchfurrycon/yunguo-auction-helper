# -*- coding: utf-8 -*-
"""重手段抓取：无头 Chrome 渲染后取 DOM 文本（用于萌百/NGA 等反爬站点）"""
import os, re, sys, html, subprocess, tempfile, json

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

def browser_exe():
    for p in (CHROME, EDGE):
        if os.path.exists(p):
            return p
    raise SystemExit("no chrome/edge")

def render(url, wait_ms=18000):
    exe = browser_exe()
    tmp = tempfile.mkdtemp(prefix="yg_")
    out = os.path.join(tmp, "dom.html")
    with open(out, "wb") as f:
        try:
            subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-sandbox",
                            "--no-first-run", "--disable-extensions",
                            "--user-data-dir=" + os.path.join(tmp, "prof"),
                            "--virtual-time-budget=" + str(wait_ms),
                            "--dump-dom", url],
                           stdout=f, stderr=subprocess.DEVNULL, timeout=180)
        except subprocess.TimeoutExpired:
            print("RENDER-TIMEOUT", file=sys.stderr)
    try:
        with open(out, "rb") as f:
            raw = f.read()
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    for enc in ("utf-8", "gbk"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", "ignore")

def to_text(h):
    h = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?s)<[^>]+>", "\n", h)
    h = html.unescape(h)
    h = re.sub(r"[ \t\u3000]+", " ", h)
    h = re.sub(r"\n{2,}", "\n", h)
    return h.strip()

if __name__ == "__main__":
    url = sys.argv[1]
    html_doc = render(url)
    txt = to_text(html_doc)
    if len(sys.argv) > 2:
        kw = sys.argv[2]
        for line in txt.split("\n"):
            if kw in line:
                print(line.strip()[:300])
    else:
        print(txt[:2000])
