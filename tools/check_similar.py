"""Similar jobs block on job pages (phone): cards, logos, text, overflow."""
import json, os
from playwright.sync_api import sync_playwright
JS = """() => { const s = document.querySelector('.tj-sim'); const old = document.querySelector('.tj360-similar-roles');
  return {sw: document.documentElement.scrollWidth, vw: innerWidth, block: !!s, oldVisible: !!(old && old.getBoundingClientRect().height > 0),
    cards: s ? [...s.querySelectorAll('.tj-sim-card')].map(c => (c.querySelector('img') ? 'logo ' : 'tile ') + c.textContent.trim().replace(/\\s+/g, ' ').slice(0, 70)) : []}; }"""
urls = os.environ["CHECK_URLS"].split()
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(**p.devices["Pixel 7"]); pg = c.new_page()
    for u in urls:
        pg.goto(u, wait_until="load", timeout=90000); pg.wait_for_timeout(2500)
        print(u.split('.com')[1], json.dumps(pg.evaluate(JS)))
    b.close()
