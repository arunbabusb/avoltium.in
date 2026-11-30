"""Read-only: Avoltium header menu structure and spacing at 1366 px (playwright)."""
import json, os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1366, "height": 800})
    pg.goto(os.environ["CHECK_URLS"].split()[0], wait_until="load", timeout=90000); pg.wait_for_timeout(3000)
    print(json.dumps(pg.evaluate("""() => {
      const lis = [...document.querySelectorAll('ul li')].filter(li => /^(News|Contact|About|Consulting)$/.test((li.querySelector('a')||{textContent:''}).textContent.trim()) && li.offsetParent);
      return lis.slice(0,4).map(li => { const a = li.querySelector('a'), ul = li.parentElement, cs = getComputedStyle(a), r = li.getBoundingClientRect();
        return {text: a.textContent.trim(), y: Math.round(r.top), x: Math.round(r.left), w: Math.round(r.width), ul: ul.className, ulParent: ul.parentElement.className.slice(0,80),
                li: li.className.slice(0,60), a: a.className.slice(0,60), pad: cs.paddingLeft + ' ' + cs.paddingRight, fs: cs.fontSize, ulW: Math.round(ul.getBoundingClientRect().width),
                wrapW: Math.round(ul.parentElement.getBoundingClientRect().width), span: (a.querySelector('span')||{className:''}).className}; });
    }"""), indent=1))
    b.close()
