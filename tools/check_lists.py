"""Phone and desktop check of TechJobs360 list pages: background, filters, cards, sticky row, overflow."""
import json, os
from playwright.sync_api import sync_playwright
JS = """() => {
  const box = s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y + scrollY), Math.round(r.width), Math.round(r.height)]; };
  const cards = [...document.querySelectorAll('div.job_listings article.job_listing, .tj360c-card')].slice(0, 3).map(a => Math.round(a.getBoundingClientRect().height));
  return {vw: innerWidth, sw: document.documentElement.scrollWidth, bg: getComputedStyle(document.body).backgroundColor, newlook: document.body.classList.contains('tj360-list-new'),
    thumb: box('.post-thumbnail'), filtersForm: box('.job_filters'), catFilters: box('.tj360c-filters'), firstCard: box('div.job_listings article.job_listing, .tj360c-card'), cards,
    btnBg: (document.querySelector('.tj360c-btn') && getComputedStyle(document.querySelector('.tj360c-btn')).backgroundColor)};
}"""
urls = os.environ["CHECK_URLS"].split()
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, ctx in (("phone", p.devices["Pixel 7"]), ("desktop", {"viewport": {"width": 1366, "height": 800}})):
        c = b.new_context(**ctx); pg = c.new_page()
        for u in urls:
            pg.goto(u, wait_until="load", timeout=90000); pg.wait_for_timeout(3000)
            d = pg.evaluate(JS)
            pg.mouse.wheel(0, 1800); pg.wait_for_timeout(800)
            d["stickyTopAfterScroll"] = pg.evaluate("() => { const f = document.querySelector('.tj360c-filters'); return f ? Math.round(f.getBoundingClientRect().top) : null; }")
            d["headerFixed"] = pg.evaluate("() => { const h = [...document.querySelectorAll('header, .site-header, .sticky-header')].map(e => getComputedStyle(e).position).join(','); return h; }")
            print(name, u.split('.com')[1], json.dumps(d))
        c.close()
    b.close()
