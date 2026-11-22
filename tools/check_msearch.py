"""Phone search icon: header fits, icon tap opens box, search lands on /jobs/ with results. Desktop: icon hidden."""
import json, os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, ctx in (("Pixel 7", p.devices["Pixel 7"]), ("Galaxy S8 360px", p.devices["Galaxy S8"]), ("Desktop", {"viewport": {"width": 1366, "height": 800}})):
        c = b.new_context(**ctx); pg = c.new_page()
        pg.goto(os.environ["CHECK_URLS"].split()[0], wait_until="load", timeout=90000); pg.wait_for_timeout(2000)
        st = pg.evaluate("""() => { const b = document.querySelector('.tj-ms-btn'); const h = document.querySelector('#masthead');
          return {sw: document.documentElement.scrollWidth, vw: innerWidth, icon: b ? getComputedStyle(b).display : 'missing', headerH: Math.round(h.getBoundingClientRect().height),
            tagline: (()=>{const t=document.querySelector('.site-description'); return t? Math.round(t.getBoundingClientRect().height):0})()}; }""")
        if st["icon"] not in ("none", "missing"):
            pg.click('.tj-ms-btn'); pg.wait_for_timeout(300)
            st["open"] = pg.evaluate("() => document.querySelector('.tj-ms-panel').classList.contains('open') && document.activeElement.name")
            pg.fill('.tj-ms-panel input', 'python'); pg.click('.tj-ms-panel button'); pg.wait_for_load_state("load"); pg.wait_for_timeout(5000)
            st["landed"] = pg.url.split('.com')[1]
            st["results"] = pg.evaluate("() => [...document.querySelectorAll('ul.job_listings li.job_listing, .job_listings .job_listing')].slice(0,4).map(e => e.querySelector('h3,h2,.position')?.textContent.trim().slice(0,50))")
            st["kw"] = pg.evaluate("() => (document.querySelector('#search_keywords')||{}).value")
        print(name, json.dumps(st))
        c.close()
    b.close()
