"""Read-only: how the article's featured image and the cookie box are put on the page."""
import re, json
from playwright.sync_api import sync_playwright
SITE = 'https://www.avoltium.in'
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(**p.devices['Pixel 7'])
    pg = ctx.new_page(); html = []
    pg.on('response', lambda r: html.append(r.text()) if r.request.resource_type == 'document' and r.url.startswith(SITE) else None)
    pg.goto(SITE + '/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/?avfix=0', wait_until='load'); pg.wait_for_timeout(2000)
    raw = html[0] if html else ''
    for m in re.finditer(r'<img\b[^>]*entry-thumb[^>]*>', raw): print('RAW FEATURED IMG', m.group(0)[:700]); break
    print('PRELOADS', re.findall(r'<link[^>]+rel=["\']preload["\'][^>]*>', raw)[:6])
    print('LIVE FEATURED', pg.evaluate("() => { const i = document.querySelector('img.entry-thumb'); if (!i) return null; const r = i.getBoundingClientRect(); return {src: i.currentSrc, w: i.naturalWidth, h: i.naturalHeight, box: [r.width, r.height, r.top], loading: i.loading, fp: i.getAttribute('fetchpriority'), parent: i.parentElement.className} }"))
    pg.close()
    pg = ctx.new_page(); html = []; scripts = []
    pg.on('response', lambda r: html.append(r.text()) if r.request.resource_type == 'document' and r.url.startswith(SITE) else None)
    pg.goto(SITE + '/pump-power-calculator/?avfix=0', wait_until='load'); pg.wait_for_timeout(3000)
    raw = html[0] if html else ''
    i = raw.find('cookieadmin'); print('cookie in raw html at', i, 'law container in raw', 'cookieadmin_law_container' in raw)
    print('COOKIE SCRIPTS', [m.group(0)[:300] for m in re.finditer(r'<script\b[^>]*cookieadmin[^>]*>', raw)][:5])
    k = raw.find('cookieadmin_law_container'); print('RAW AROUND BANNER', raw[max(0, k-300):k+500] if k >= 0 else '')
    print('BANNER LIVE', pg.evaluate("() => { const e = document.querySelector('.cookieadmin_law_container'); if (!e) return null; const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return {display: s.display, vis: s.visibility, box: [r.width, r.height, r.top], cls: e.className} }"))
    br.close()
