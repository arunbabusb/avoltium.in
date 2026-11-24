"""Phone width: walk up from an element and print each ancestor's width, padding, margin and max-width: CHECK_URLS='URL SELECTOR'."""
import os, json
from playwright.sync_api import sync_playwright
u, sel = os.environ["CHECK_URLS"].split(maxsplit=1)
JS = """(sel) => { const out = []; let e = document.querySelector(sel);
  while (e && e !== document.body) { const c = getComputedStyle(e), r = e.getBoundingClientRect();
    out.push([e.tagName + '.' + (e.className || '').toString().slice(0, 55), Math.round(r.left), Math.round(r.width), c.paddingLeft + '/' + c.paddingRight, c.marginLeft + '/' + c.marginRight, c.maxWidth, c.width]); e = e.parentElement; }
  return out; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(**p.devices["Pixel 7"])
    pg = ctx.new_page(); pg.goto(u, wait_until="load", timeout=60000); pg.wait_for_timeout(2500)
    for row in pg.evaluate(JS, sel): print("W", json.dumps(row))
    b.close()
