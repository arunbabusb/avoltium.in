"""Home: the latest articles section - structure, images, sizes (phone)."""
import json, os
from playwright.sync_api import sync_playwright
JS = """() => { const s = document.querySelector('#blog-section, .blog-section'); if (!s) return {none: true, ids: [...document.querySelectorAll('section[id], div[id$="section"]')].map(e => e.id)};
  const arts = [...s.querySelectorAll('article')];
  return {sel: s.tagName + '#' + s.id + '.' + s.className, h: Math.round(s.getBoundingClientRect().height), n: arts.length,
    items: arts.slice(0, 4).map(a => ({cls: a.className.slice(0, 80), img: !!a.querySelector('img'), imgsrc: (a.querySelector('img')||{}).currentSrc?.slice(-60), title: (a.querySelector('h2,h3')||{}).textContent?.trim().slice(0, 60), h: Math.round(a.getBoundingClientRect().height)})),
    html: s.outerHTML.replace(/\\s+/g, ' ').slice(0, 2200), after: (s.nextElementSibling||{}).id || (s.nextElementSibling||{}).className}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(**p.devices["Pixel 7"]); pg = c.new_page()
    pg.goto(os.environ["CHECK_URLS"].split()[0], wait_until="load", timeout=90000); pg.wait_for_timeout(2500)
    print("BLOG", json.dumps(pg.evaluate(JS)))
    b.close()
