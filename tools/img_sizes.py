"""Rendered vs natural size of images whose src contains a name, on phone and laptop: CHECK_URLS='URL NAME'."""
import os, json
from playwright.sync_api import sync_playwright
u, name = os.environ["CHECK_URLS"].split()[:2]
JS = """(n) => [...document.querySelectorAll('img')].filter(i => (i.currentSrc || i.src).includes(n)).map(i => { const r = i.getBoundingClientRect();
  return [i.className.slice(0, 40), Math.round(r.width) + 'x' + Math.round(r.height), i.naturalWidth + 'x' + i.naturalHeight, r.width > 0, window.devicePixelRatio]; })"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for name_, ctx in (("phone", p.devices["Pixel 7"]), ("laptop", {"viewport": {"width": 1280, "height": 900}, "device_scale_factor": 1})):
        pg = b.new_context(**ctx).new_page(); pg.goto(u, wait_until="load", timeout=60000); pg.mouse.wheel(0, 20000); pg.wait_for_timeout(2500)
        for row in pg.evaluate(JS, name): print("IMG", name_, json.dumps(row))
    b.close()
