"""Which element is painted on top of a title, in the same way the screenshot workflow loads the page: CHECK_URLS='URL SELECTOR'."""
import os, json
from playwright.sync_api import sync_playwright
u, sel = os.environ["CHECK_URLS"].split(maxsplit=1)
JS = """(sel) => { const el = document.querySelector(sel); const r = el.getBoundingClientRect();
  const x = r.left + Math.min(30, r.width / 2), y = r.top + r.height / 2;
  const top = document.elementFromPoint(x, y);
  const st = (e) => { const c = getComputedStyle(e); return [e.tagName, (e.className||'').toString().slice(0,60), c.position, c.zIndex, c.opacity, c.transform.slice(0,30), c.willChange, c.isolation]; };
  const chain = []; let e = el.closest('.td-module-container'); 
  e.querySelectorAll('*').forEach(n => { const c = getComputedStyle(n); if (c.position !== 'static' || c.transform !== 'none' || c.opacity !== '1' || c.zIndex !== 'auto') chain.push(st(n)); });
  return {rect: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)], top: top ? st(top) : null, positioned: chain}; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for kind, vp in (("desktop", {"width": 1280, "height": 900}),):
        ctx = b.new_context(viewport=vp, device_scale_factor=1)
        pg = ctx.new_page(); pg.goto(u, wait_until="load", timeout=60000); pg.wait_for_timeout(3500)
        print(kind, json.dumps(pg.evaluate(JS, sel), indent=0)[:3000])
    b.close()
