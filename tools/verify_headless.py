# -*- coding: utf-8 -*-
"""用无头浏览器复核那些被反爬挡住的来源页（萌百 / NGA / 需 JS 渲染的媒体页）
用法：
    python tools/verify_headless.py                # 复核 corpus 里 verify=PARTIAL 的条目
    python tools/verify_headless.py --url URL --text 文本片段
"""
import os, re, sys, json, html, shutil, subprocess, tempfile, argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]

def browser():
    for b in BROWSERS:
        if os.path.exists(b):
            return b
    raise SystemExit("找不到 Chrome/Edge")

def render(url, wait_ms=20000, profile=None):
    """渲染页面并返回 DOM 文本；profile 可指向已登录的用户目录"""
    exe = browser()
    tmp = tempfile.mkdtemp(prefix="ygv_")
    out = os.path.join(tmp, "dom.html")
    prof = profile or os.path.join(tmp, "prof")
    ua = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
    cmd = ("& '{exe}' --headless=new --disable-gpu --no-sandbox --user-data-dir={prof} "
           "--user-agent='{ua}' "
           "--virtual-time-budget={wait} --dump-dom '{url}' 2>$null | "
           "Out-File -Encoding utf8 '{out}'").format(
        exe=exe, prof=prof, ua=ua, wait=wait_ms, url=url, out=out)
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", cmd], timeout=180,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with open(out, "rb") as f:
            raw = f.read()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for enc in ("utf-8", "gbk"):
        try:
            doc = raw.decode(enc)
            break
        except Exception:
            doc = raw.decode("utf-8", "ignore")
    return doc

def to_text(doc):
    doc = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", doc)
    doc = re.sub(r"(?s)<[^>]+>", "\n", doc)
    doc = html.unescape(doc)
    return re.sub(r"\s+", "", doc)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url"); ap.add_argument("--text"); ap.add_argument("--profile")
    a = ap.parse_args()
    if a.url and a.text:
        page = to_text(render(a.url, profile=a.profile))
        print("FOUND" if to_text(a.text) in page else "NOT-FOUND", len(page))
        return 0
    P = os.path.join(ROOT, "yunguo", "bible.json")
    d = json.load(open(P, encoding="utf-8"))
    todo = [e for e in d if e.get("verify") == "PARTIAL"]
    print("todo", len(todo))
    up = 0
    for e in todo:
        try:
            page = to_text(render(e["url"], profile=a.profile))
        except Exception as ex:
            print("ERR", e.get("name"), ex); continue
        if to_text(e["text"]) in page:
            e["verify"] = "FULL_HEADLESS"; up += 1
    json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("upgraded", up)

if __name__ == "__main__":
    sys.exit(main())
