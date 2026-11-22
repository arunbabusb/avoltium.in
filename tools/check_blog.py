"""Home: the latest articles section - structure, images, sizes (phone)."""
import json, os
from playwright.sync_api import sync_playwright
JS = """() => { const s = document.querySelector('#blog-section, .blog-section'); if (!s) return {none: true, ids: [...document.querySelectorAll('section[id], div[id$="section"]')].map(e => e.id)};
  const arts = [...s.querySelectorAll('article, .tj-art-card')]; const tl = document.querySelector('.tj-tools');
  return {sel: s.tagName + '#' + s.id + '.' + s.className, h: Math.round(s.getBoundingClientRect().height), n: arts.length,
    items: arts.slice(0, 4).map(a => ({cls: a.className.slice(0, 80), img: !!a.querySelector('img'), imgOk: (a.querySelector('img')||{}).naturalWidth > 0, title: (a.querySelector('h2,h3,.tj-art-title')||{}).textContent?.trim().slice(0, 60), h: Math.round(a.getBoundingClientRect().height)})),
    sw: document.documentElement.scrollWidth, tools: tl ? [...tl.querySelectorAll('.tj-tool')].map(t => t.textContent.trim().slice(0,40)) : null, toolsH: tl ? Math.round(tl.getBoundingClientRect().height) : 0, adBefore: !!(s.previousElementSibling && /ad/.test(s.previousElementSibling.className)), meta: [...s.querySelectorAll('.tj-art-meta')].map(m=>m.textContent), after: (s.nextElementSibling||{}).id || (s.nextElementSibling||{}).className}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(**p.devices["Pixel 7"]); pg = c.new_page()
    pg.goto(os.environ["CHECK_URLS"].split()[0], wait_until="load", timeout=90000); pg.wait_for_timeout(1500); pg.evaluate("document.querySelector('#blog-section').scrollIntoView()"); pg.wait_for_timeout(2500)
    print("BLOG", json.dumps(pg.evaluate(JS)))
    b.close()
