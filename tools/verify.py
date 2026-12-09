# -*- coding: utf-8 -*-
"""逐条回访：抓取每条圣经的 url，核对 text 是否真的在页面上"""
import json, os, re, sys, html, ssl, urllib.request, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "yunguo", "bible.json")
OUT = os.path.join(ROOT, "verify_report.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

def fetch(url):
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": UA,
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": url.split("/")[0] + "//" + url.split("/")[2] + "/",
        })
        with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
            raw = r.read()
        for enc in ("utf-8", "gbk", "gb18030"):
            try:
                return r.status, raw.decode(enc, "ignore")
            except Exception:
                continue
        return r.status, raw.decode("utf-8", "ignore")
    except Exception as ex:
        return 0, "ERR:" + str(ex)[:120]

def plain(h):
    h = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?s)<[^>]+>", " ", h)
    h = html.unescape(h)
    return h

def norm(s):
    return re.sub(r"[\s\u3000]+", "", s or "")

def chunks(t):
    parts = [x for x in re.split(r"[。！？；\n]", t) if len(x.strip()) >= 8]
    return parts or [t]

def check(entry, page):
    t = norm(entry.get("text", ""))
    p = norm(plain(page))
    if not t:
        return "EMPTY", 0.0
    if t in p:
        return "FULL", 1.0
    cs = chunks(entry.get("text", ""))
    hit = sum(1 for c in cs if norm(c) and norm(c) in p)
    ratio = hit / max(1, len(cs))
    if ratio >= 0.7:
        return "PARTIAL", ratio
    return "MISS", ratio

def one(e):
    url = e.get("url") or ""
    if not url:
        return dict(id=e.get("name"), url="", status="NOURL", ratio=0, short=len(e.get("text", "")) < 40)
    code, page = fetch(url)
    if code == 0:
        return dict(id=e.get("name"), url=url, status="UNREACH", ratio=0,
                    short=len(e.get("text", "")) < 40, err=page[:80])
    st, ratio = check(e, page)
    return dict(id=e.get("name"), url=url, status=st, ratio=round(ratio, 2),
                short=len(e.get("text", "")) < 40, len=len(e.get("text", "")))

def main():
    d = json.load(open(P, encoding="utf-8"))
    print("checking", len(d), "entries ...", flush=True)
    res = []
    with cf.ThreadPoolExecutor(max_workers=16) as ex:
        for i, r in enumerate(ex.map(one, d), 1):
            res.append(r)
            if i % 25 == 0:
                print("  ", i, flush=True)
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from collections import Counter
    c = Counter(r["status"] for r in res)
    print("RESULT:", dict(c))
    print("短文本(<40字):", sum(1 for r in res if r.get("short")))
    for st in ("MISS", "PARTIAL", "UNREACH", "NOURL"):
        bad = [r for r in res if r["status"] == st]
        if bad:
            print("--", st, len(bad), [b["id"][:14] for b in bad[:8]])

if __name__ == "__main__":
    main()
