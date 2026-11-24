"""Computed styles of an element in a real browser at laptop and phone width: CHECK_URLS='URL CSS-SELECTOR'."""
import os, json
from playwright.sync_api import sync_playwright
u, sel = os.environ["CHECK_URLS"].split(maxsplit=1)
JS = """(sel) => { const el = document.querySelector(sel); if (!el) return 'not found';
  const out = []; let e = el;
  for (let i = 0; e && i < 8; i++, e = e.parentElement) { const c = getComputedStyle(e);
    out.push([e.tagName + '.' + (e.className || '').toString().slice(0, 50), c.color, c.opacity, c.textShadow.slice(0, 40), c.position, c.zIndex, c.filter, c.mixBlendMode]); }
  const b = getComputedStyle(el.closest('.td-module-container').querySelector('.td-image-wrap'), '::before');
  out.push(['image-wrap::before', b.backgroundImage.slice(0, 120), b.zIndex, b.content]);
  return out; }"""
with sync_playwright() as p:
    br = p.chromium.launch()
    for w, h in ((1280, 900), (390, 844)):
        pg = br.new_page(viewport={"width": w, "height": h}); pg.goto(u, wait_until="networkidle", timeout=90000); pg.wait_for_timeout(4000)
        print("== width", w)
        for row in pg.evaluate(JS, sel): print("  ", json.dumps(row))
        g = pg.query_selector('.td-big-grid-flex')
        if g: g.screenshot(path=f"grid-{w}.png")
    br.close()
