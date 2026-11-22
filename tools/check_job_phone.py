"""Phone check of a TechJobs360 job page: layout boxes, sizes, overflow."""
import json, os
from playwright.sync_api import sync_playwright
U = os.environ.get("CHECK_URLS").split()[0]
JS = """() => {
  const box = s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return {x: Math.round(r.x), y: Math.round(r.y + scrollY), w: Math.round(r.width), h: Math.round(r.height), fs: cs.fontSize, fw: cs.fontWeight}; };
  return {vw: innerWidth, sw: document.documentElement.scrollWidth, bg: getComputedStyle(document.body).backgroundColor,
    banner: box('#content > header.entry-header'), card: box('.site-main > article'), h1: box('.entry-header h1'),
    hero: box('.tj-hero'), logo: box('.tj-hero-logo'), co: box('.tj-hero-co'), meta: box('.tj-hero-meta'), apply: box('.tj-apply-top'),
    firstHeading: box('.job_description h2'), para: box('.job_description p'), li: box('.job_description li'),
    adTop: box('.tj360-ad-slot-leaderboard'), appBtn: box('.job_application .application_button'), desc: box('.job_description')};
}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(**p.devices["Pixel 7"]); pg = c.new_page()
    pg.goto(U, wait_until="load", timeout=90000); pg.wait_for_timeout(2500)
    print(json.dumps(pg.evaluate(JS)))
    b.close()
