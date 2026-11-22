"""Phone: what fills the top of a page (elements between the header and the first form/list)."""
import json, os
from playwright.sync_api import sync_playwright
U = os.environ["CHECK_URLS"].split()[0]
JS = """() => [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect(); const y = r.y + scrollY;
   return r.height > 30 && y < 700 && y + r.height > 80 && e.children.length < 8 && !e.closest('header.site-header'); })
  .slice(0, 30).map(e => { const r = e.getBoundingClientRect(); return e.tagName + '.' + String(e.className).slice(0, 40) + ' y' + Math.round(r.y + scrollY) + ' h' + Math.round(r.height) + ' ' + (e.textContent || '').trim().replace(/\\s+/g, ' ').slice(0, 40); })"""
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(**p.devices["Pixel 7"]); pg = c.new_page()
    pg.goto(U, wait_until="load", timeout=90000); pg.wait_for_timeout(3000)
    print("\n".join(pg.evaluate(JS))); b.close()
