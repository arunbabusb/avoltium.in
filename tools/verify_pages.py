"""Open pages as a phone and a laptop; report status, redirects, emails, theme title, and screenshot."""
import json, os, re
from playwright.sync_api import sync_playwright
URLS = os.environ["CHECK_URLS"].split()
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
with sync_playwright() as p:
    b = p.chromium.launch()
    for i, u in enumerate(URLS):
        for name, ctx in (("mob", p.devices["Pixel 7"]), ("desk", {"viewport": {"width": 1280, "height": 900}})):
            c = b.new_context(**ctx); pg = c.new_page()
            try:
                r = pg.goto(u, wait_until="load", timeout=60000); pg.wait_for_timeout(2500)
                info = pg.evaluate("""() => ({
                  lp: !!document.querySelector('.lp'),
                  h1: [...document.querySelectorAll('h1')].filter(h => h.offsetParent).map(h => h.textContent.trim().slice(0,30) + ' <' + h.className + ' | ' + (h.parentElement.className||h.parentElement.tagName) + ' | ' + ((h.parentElement.parentElement||{}).className||'') + '>'),
                  chips: [...document.querySelectorAll('.tj360-co a, .tj360-plat-card strong')].map(a => a.textContent.trim()).slice(0,12),
                  chipLogos: [...document.querySelectorAll('.tj360-co a')].map(a => a.textContent.trim() + ':' + (a.querySelector('img') ? 'logo' : '-')),
                  cardLogos: [...document.querySelectorAll('.tj360c-list img')].slice(0,6).map(i => (i.getAttribute('src')||'').split('/').pop().slice(0,40)),
                  cards: document.querySelectorAll('.tj360c-list article, .tj360c-list .tj360c-card').length,
                  font: document.querySelector('.lp') ? getComputedStyle(document.querySelector('.lp p')).fontFamily.slice(0,30) + ' ' + getComputedStyle(document.querySelector('.lp p')).fontSize : '',
                  logo: !!document.querySelector('.lp-logo') && document.querySelector('.lp-logo').naturalWidth > 0,
                  overflow: document.documentElement.scrollWidth > innerWidth + 2,
                  sw: document.documentElement.scrollWidth, iw: innerWidth,
                  wide: [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.right > innerWidth + 1; })
                        .filter(e => ![...e.children].some(c => c.getBoundingClientRect().right > innerWidth + 1))
                        .slice(0, 8).map(e => e.tagName + '#' + e.id + '.' + String(e.className).slice(0, 50) + ' L' + Math.round(e.getBoundingClientRect().left) + ' R' + Math.round(e.getBoundingClientRect().right) + ' <' + (e.parentElement && (e.parentElement.id || String(e.parentElement.className).slice(0,40))) + '>'),
                  text: document.body.innerText })""")
                emails = sorted(set(EMAIL.findall(info.pop("text"))))
                print(name, r.status if r else "?", u, "->", pg.url if pg.url != u else "same", json.dumps(info), "emails", emails)
                if i < 6:
                    pg.screenshot(path=f"shot_{i}_{name}.png")
                    if pg.locator(".lp-related").count():
                        pg.locator(".lp-related").first.screenshot(path=f"related_{i}_{name}.png")
                        print("related links:", pg.eval_on_selector_all(".lp-related a", "els => els.map(e => e.textContent + ' [' + Math.round(e.getBoundingClientRect().x) + ',' + Math.round(e.getBoundingClientRect().y) + ']').join(' | ')"))
            except Exception as e:
                print(name, "ERR", u, str(e)[:100])
            c.close()
    b.close()
