"""Footer check on phone and desktop: colours, layout, overflow."""
import json, os
from playwright.sync_api import sync_playwright
U = os.environ.get("CHECK_URLS").split()[0]
JS = """() => {
  const st = s => { const e = document.querySelector(s); if (!e) return null; const cs = getComputedStyle(e); const r = e.getBoundingClientRect();
    return {bg: cs.backgroundColor, color: cs.color, w: Math.round(r.width), h: Math.round(r.height)}; };
  const cols = [...document.querySelectorAll('.tj360-foot-col')].map(c => { const r = c.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.width)]; });
  return {vw: innerWidth, sw: document.documentElement.scrollWidth, foot: st('.tj360-foot'), head: st('.tj360-foot-h'), link: st('.tj360-foot li a'),
    intro: st('.tj360-foot p'), copyright: st('#colophon .footer-b'), legal: st('.tj360-legal'), cols};
}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, ctx in (("phone", p.devices["Pixel 7"]), ("desktop", {"viewport": {"width": 1366, "height": 800}})):
        c = b.new_context(**ctx); pg = c.new_page()
        pg.goto(U, wait_until="load", timeout=90000); pg.wait_for_timeout(1500)
        print(name, json.dumps(pg.evaluate(JS)))
        c.close()
    b.close()
