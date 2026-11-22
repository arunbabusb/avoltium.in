"""Phone header: visible elements in the top bar, search forms, header HTML (trimmed)."""
import json, os, re
from playwright.sync_api import sync_playwright
JS = """() => { const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.top < 90; };
  const hdr = document.querySelector('#masthead, header.site-header, .site-header');
  const top = [...document.querySelectorAll('header *')].filter(e => vis(e) && e.children.length === 0).map(e => e.tagName + '.' + (e.className||'').toString().slice(0,50) + ' [' + Math.round(e.getBoundingClientRect().left) + ',' + Math.round(e.getBoundingClientRect().top) + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height) + '] ' + (e.textContent||'').trim().slice(0,20));
  const forms = [...document.querySelectorAll('form')].map(f => (f.getAttribute('action')||'') + ' ' + f.className + ' inputs=' + [...f.querySelectorAll('input,select')].map(i => i.name).join(',') + ' vis=' + (f.getBoundingClientRect().height>0));
  return {sw: document.documentElement.scrollWidth, top, forms, mob: (document.querySelector('.mobile-header')||{}).outerHTML?.replace(/\\s+/g,' ').slice(0,2500)}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(**p.devices["Pixel 7"]); pg = c.new_page()
    for u in os.environ["CHECK_URLS"].split():
        pg.goto(u, wait_until="load", timeout=90000); pg.wait_for_timeout(2500)
        print(u.split('.com')[1], json.dumps(pg.evaluate(JS), indent=0))
    b.close()
