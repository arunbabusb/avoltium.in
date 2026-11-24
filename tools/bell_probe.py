"""Phone: notification bell opacity at the top of the page and after scrolling into the text."""
import os
from playwright.sync_api import sync_playwright
u = os.environ["CHECK_URLS"].split()[0]
JS = "() => { const b = document.querySelector('prompticon3, .webpushr-toggle-bell-popup'); if (!b) return 'no bell'; const c = getComputedStyle(b), r = b.getBoundingClientRect(); return [c.opacity, c.pointerEvents, Math.round(r.left), Math.round(r.top), Math.round(r.width), document.body.classList.contains('av-reading')]; }"
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(**p.devices["Pixel 7"]); pg = ctx.new_page()
    pg.goto(u, wait_until="load", timeout=60000); pg.wait_for_timeout(6000)
    print("BELL top:", pg.evaluate(JS))
    pg.mouse.wheel(0, 900); pg.wait_for_timeout(1200)
    print("BELL scrolled:", pg.evaluate(JS))
    pg.mouse.wheel(0, -2000); pg.wait_for_timeout(1200)
    print("BELL back at top:", pg.evaluate(JS))
    b.close()
