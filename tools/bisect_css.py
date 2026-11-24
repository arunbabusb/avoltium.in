"""Measure a card title's brightness at laptop width with each rule of <style id=STYLEID> removed in turn: CHECK_URLS='URL STYLEID'."""
import os, io, subprocess, sys
subprocess.run([sys.executable, '-m', 'pip', 'install', '--quiet', 'pillow'], check=True)
from PIL import Image
from playwright.sync_api import sync_playwright
u, sid = os.environ["CHECK_URLS"].split()[:2]
def bright(pg):
    el = pg.query_selector('.td-big-grid-flex-post-3 .entry-title')
    im = Image.open(io.BytesIO(el.screenshot())).convert('RGB')
    return sum(1 for p in im.getdata() if min(p) > 235)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
    pg = ctx.new_page(); pg.goto(u, wait_until="load", timeout=60000); pg.wait_for_timeout(3500)
    print("BIS with all rules:", bright(pg))
    n = pg.evaluate("(s) => { const st = document.getElementById(s); return st ? st.sheet.cssRules.length : -1 }", sid)
    print("BIS rules in", sid, n)
    for i in range(max(n, 0)):
        txt = pg.evaluate("([s,i]) => { const r = document.getElementById(s).sheet.cssRules[i]; return r.cssText.slice(0, 140); }", [sid, i])
        pg.evaluate("([s,i]) => { const sh = document.getElementById(s).sheet; window.__r = sh.cssRules[i].cssText; sh.deleteRule(i); }", [sid, i])
        pg.wait_for_timeout(300)
        print(f"BIS without rule {i}: {bright(pg)} | {txt}")
        pg.evaluate("([s,i]) => { document.getElementById(s).sheet.insertRule(window.__r, i); }", [sid, i])
    pg.evaluate("(s) => document.getElementById(s).remove()", sid); pg.wait_for_timeout(300)
    print("BIS whole block removed:", bright(pg))
    print("BIS meta z:", pg.evaluate("() => getComputedStyle(document.querySelector('.td-big-grid-flex-post-3 .td-module-meta-info')).zIndex"))
    b.close()
