"""Clearer job cards check: New tags, pay, age, places on home, /jobs/, category and a job page."""
import json, os
from playwright.sync_api import sync_playwright
JS = """() => {
  const t = s => [...document.querySelectorAll(s)].slice(0, 5).map(e => e.textContent.trim().replace(/\\s+/g, ' ').slice(0, 40));
  return {sw: document.documentElement.scrollWidth, vw: innerWidth, newTags: document.querySelectorAll('.tj-new').length, pay: t('.tj-pay'), ago: t('.tj-ago, .tj360c-date'),
    places: t('.company-address, .tj360c-meta'), heroMeta: t('.tj-hero-meta')};
}"""
urls = os.environ["CHECK_URLS"].split()
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(**p.devices["Pixel 7"]); pg = c.new_page()
    for u in urls:
        pg.goto(u, wait_until="load", timeout=90000); pg.wait_for_timeout(4500)
        print(u.split('.com')[1], json.dumps(pg.evaluate(JS)))
    b.close()
