"""Laptop-width probe of a big-grid card: title colour, fill, weight, opacity and both picture shade layers."""
import os, json
from playwright.sync_api import sync_playwright
u = os.environ["CHECK_URLS"].split()[0]
JS = """() => { const a = document.querySelector('.td-big-grid-flex-post-3 .entry-title a'); const c = getComputedStyle(a);
  const w = a.closest('.td-module-container').querySelector('.td-image-wrap');
  const b = getComputedStyle(w, '::before'), af = getComputedStyle(w, '::after'), th = getComputedStyle(w.querySelector('.td-thumb-css'));
  const r = a.getBoundingClientRect(); const top = document.elementFromPoint(r.left + 20, r.top + r.height / 2);
  return {color: c.color, fill: c.webkitTextFillColor, weight: c.fontWeight, font: c.fontFamily.slice(0, 40), opacity: c.opacity, filter: c.filter,
    before: [b.content, b.backgroundImage.slice(0, 110), b.zIndex, b.opacity], after: [af.content, af.backgroundImage.slice(0, 80)],
    thumb: [th.opacity, th.filter], top: top.tagName + '.' + top.className.toString().slice(0, 40),
    styleBlocks: [...document.querySelectorAll('style[id]')].map(s => s.id).filter(i => /av|td|lite/i.test(i)).slice(0, 20)}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
    pg = ctx.new_page(); pg.goto(u, wait_until="load", timeout=60000); pg.wait_for_timeout(3500)
    print("PROBE", json.dumps(pg.evaluate(JS)))
    b.close()
