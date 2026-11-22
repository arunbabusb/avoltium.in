"""Where the site's own ad boxes sit on job, home and category pages (preview and live)."""
import json, os
from playwright.sync_api import sync_playwright
JS = """() => {
  const ads = [...document.querySelectorAll('.tj360-ad-slot, .tj360c-ad')];
  const where = ads.map(a => {
    if (a.closest('.job_description')) { let p = a.previousElementSibling; return 'in-description after ' + (p ? p.tagName + ':' + (p.textContent||'').trim().slice(0,20) : '-'); }
    if (a.classList.contains('tj360c-ad-inlist')) { let n = 0, e = a; while ((e = e.previousElementSibling)) { if (e.classList.contains('tj360c-card')) n++; } return 'in-list after card ' + n; }
    if (a.classList.contains('tj360-home-ad')) { let n = 0, e = a; while ((e = e.previousElementSibling)) { if (e.tagName === 'ARTICLE') n++; } return (a.classList.contains('tj360-home-ad-2') ? 'home before articles' : 'home after job ' + n); }
    return String(a.className).replace('tj360-ad-slot ', '').slice(0, 40);
  });
  const side = document.querySelector('.tj360c-ad-side');
  return {sw: document.documentElement.scrollWidth, vw: innerWidth, ads: where, sidePos: side ? getComputedStyle(side).position : null};
}"""
urls = os.environ["CHECK_URLS"].split()
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={"width": 1366, "height": 800}); pg = c.new_page()
    for u in urls:
        pg.goto(u, wait_until="load", timeout=90000); pg.wait_for_timeout(2500)
        print(u.split('.com')[1], json.dumps(pg.evaluate(JS)))
    b.close()
