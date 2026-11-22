"""Phone check of the TechJobs360 home page: hero, search, chips, job cards, overflow."""
import json, os
from playwright.sync_api import sync_playwright
U = os.environ.get("CHECK_URLS").split()[0]
JS = """() => {
  const box = s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y + scrollY), Math.round(r.width), Math.round(r.height)]; };
  const cards = [...document.querySelectorAll('#job-posting-section article.job_listing')].slice(0, 3).map(a => { const r = a.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; });
  return {vw: innerWidth, sw: document.documentElement.scrollWidth, bg: getComputedStyle(document.body).backgroundColor,
    banner: box('#banner-section'), title: box('.tj-home-title'), sub: box('.tj-home-sub'), subColor: (document.querySelector('.tj-home-sub') && getComputedStyle(document.querySelector('.tj-home-sub')).color),
    search: box('.search_jobs'), chips: box('.tj-home-chips'), firstCard: box('#job-posting-section article.job_listing'), cards,
    more: box('.tj-home-more'), jobsTitle: (document.querySelector('#job-posting-section .section-title') || {}).textContent, h1s: document.querySelectorAll('h1').length};
}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(**p.devices["Pixel 7"]); pg = c.new_page()
    pg.goto(U, wait_until="load", timeout=90000); pg.wait_for_timeout(2500)
    print(json.dumps(pg.evaluate(JS)))
    b.close()
