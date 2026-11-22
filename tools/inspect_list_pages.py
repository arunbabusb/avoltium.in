"""Read-only: structure of job list pages (desktop), first card markup, filters."""
import json, os, re
from playwright.sync_api import sync_playwright
JS = """() => {
  const walk = (el, d) => { const out = []; for (const c of el.children) { const r = c.getBoundingClientRect();
      if (r.height < 4 || ['SCRIPT','STYLE','LINK','NOSCRIPT','INS'].includes(c.tagName)) continue;
      out.push('-'.repeat(d) + c.tagName + (c.id ? '#' + c.id.slice(0, 24) : '') + '.' + String(c.className).trim().split(/\\s+/).slice(0, 3).join('.').slice(0, 50) + ' y' + Math.round(r.y + scrollY) + ' h' + Math.round(r.height) + ' w' + Math.round(r.width));
      if (d < 4) out.push(...walk(c, d + 1)); } return out; };
  const main = document.querySelector('#primary') || document.querySelector('#content') || document.body;
  const card = document.querySelector('ul.job_listings li.job_listing, .tj360c-card, article.job_listing, .tj360c-grid > *');
  return {body: document.body.className.slice(0, 160), bg: getComputedStyle(document.body).backgroundColor,
    banner: !!document.querySelector('#content > header.entry-header, .page-header'), tree: walk(main, 0).slice(0, 45),
    card: card ? card.outerHTML.replace(/https?:[^"']+/g, 'U').replace(/data:[^"']+/g, 'D').replace(/\\s+/g, ' ').slice(0, 1400) : null,
    cardCount: document.querySelectorAll('ul.job_listings li.job_listing, .tj360c-card').length,
    filters: [...document.querySelectorAll('.job_filters, .tj360c-filters, .tj360c-chips, nav[class*=filter]')].map(f => f.className + ' h' + Math.round(f.getBoundingClientRect().height))};
}"""
urls = os.environ["CHECK_URLS"].split()
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={"width": 1366, "height": 900}); pg = c.new_page()
    for u in urls:
        pg.goto(u, wait_until="load", timeout=90000); pg.wait_for_timeout(3500)
        print("=====", u); print(json.dumps(pg.evaluate(JS), indent=1)[:7000])
    b.close()
