"""Read-only with the fix in preview: on the laptop pages that differed, which elements change size or place."""
import sys, time, json
sys.path.insert(0, 'tools/speedfix'); import run as R
from playwright.sync_api import sync_playwright
JS = """() => { const out = {}; const walk = (e, path) => { const r = e.getBoundingClientRect();
  out[path] = [Math.round(r.top + scrollY), Math.round(r.height), Math.round(r.left), Math.round(r.width), (e.getAttribute('style') || '').slice(0, 120), (e.className && e.className.baseVal === undefined ? e.className : '').slice(0, 80)];
  [...e.children].forEach((c, i) => walk(c, path + '>' + c.tagName.toLowerCase() + i)); }; walk(document.body, 'body'); return out; }"""
def snap(ctx, url):
    pg = ctx.new_page(); pg.route('**/*', lambda r: r.abort() if R.ADS.search(r.request.url) else r.continue_())
    pg.goto(url, wait_until='load', timeout=120000); pg.wait_for_timeout(2500)
    h = pg.evaluate('document.documentElement.scrollHeight')
    for y in range(0, min(h, 14000), 700): pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(100)
    pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(1200)
    d = pg.evaluate(JS); d['_height'] = pg.evaluate('document.documentElement.scrollHeight'); pg.close(); return d
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={'width': 1366, 'height': 900}, reduced_motion='reduce')
    for path in ['/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/', '/pump-power-calculator/', '/about/']:
        t = str(int(time.time() * 1000)); u0 = R.SITE + path + '?avfix=0&r=' + t; u1 = R.SITE + path + '?avfix=1&r=' + t
        snap(ctx, u0); snap(ctx, u1)   # warm the page cache, as visitors get it
        a = snap(ctx, u0); b = snap(ctx, u1)
        print('DIAG', path, 'height without', a['_height'], 'with', b['_height'])
        n = 0
        for k in a:
            if k == '_height' or k not in b: continue
            if a[k][:4] != b[k][:4] and (a[k][1] != b[k][1] or a[k][3] != b[k][3]):
                print('  DIFF', k[-90:], 'without', a[k], 'with', b[k]); n += 1
                if n >= 14: break
        only = [k for k in a if k not in b][:5] + [k for k in b if k not in a][:5]
        if only: print('  ONLY IN ONE', only)
    br.close()
