"""Phone view: what the mobile menu holds (by menu block), and what the footer links to."""
import json, os
from playwright.sync_api import sync_playwright
U = os.environ.get("CHECK_URLS", "https://www.techjobs360.com/").split()[0]
JS = """() => {
  const vis = e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  const navs = [...document.querySelectorAll('nav, .mobile-menu, [class*=mobile-menu], [id*=mobile]')].filter(n => n.querySelector('a'));
  const blocks = navs.map(n => ({sel: n.tagName + '#' + n.id + '.' + String(n.className).replace(/\\s+/g, '.').slice(0, 80),
      visible: vis(n), top: [...n.querySelectorAll(':scope > ul > li > a, :scope > div > ul > li > a')].map(a => a.textContent.trim()).slice(0, 20),
      all: n.querySelectorAll('a').length, visibleLinks: [...n.querySelectorAll('a')].filter(vis).map(a => a.textContent.trim()).slice(0, 40)}));
  const foot = document.querySelector('footer, #colophon, .site-footer');
  return {blocks, footer: foot ? [...foot.querySelectorAll('a')].map(a => a.textContent.trim() + ' ' + a.getAttribute('href').replace(location.origin, '')).slice(0, 60) : 'no footer'};
}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(**p.devices["Pixel 7"]); pg = c.new_page()
    pg.goto(U, wait_until="load", timeout=90000); pg.wait_for_timeout(2500)
    toggles = pg.locator("button[class*=toggle], .mobile-menu-toggle, .menu-toggle, button[aria-controls], .toggle-btn, [class*=hamburger]")
    print("toggles:", toggles.count())
    for i in range(toggles.count()):
        t = toggles.nth(i)
        if t.is_visible():
            print("clicking toggle:", t.evaluate("e => e.outerHTML.slice(0,160)")); t.click(); pg.wait_for_timeout(1500); break
    print(json.dumps(pg.evaluate(JS), indent=1)[:9000])
    b.close()
