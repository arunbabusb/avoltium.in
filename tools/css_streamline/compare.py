"""Read-only look check: each page is drawn twice in a real browser, as live and with the eight
site-wide Avoltium style blocks swapped for one merged block (only in this test browser), and the
screenshots are compared pixel by pixel. Usage: python compare.py OUTDIR merged.css [merged2.css ...]"""
import re, sys, os, json, io
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
OUT = sys.argv[1]; MERGED = sys.argv[2:]
os.makedirs(OUT, exist_ok=True)
IDS = ['av-readability', 'av-design-2026', 'av-header-layout', 'av-design-a-site', 'av-cards', 'av-polish', 'av-menu-fit', 'av-mobile-menu']
PAGES = ['/', '/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/', '/pump-power-calculator/', '/lcoh-calculator/',
         '/calculators/', '/free-courses/', '/learning-paths/', '/about/', '/contact/', '/consulting/', '/2026/11/20/npsh-explained-how-to-avoid-pump-cavitation/']
BLOCK = re.compile(r'(googlesyndication|doubleclick|fundingchoices|googletagmanager|google-analytics|webpushr|adtrafficquality|gstatic\.com/recaptcha)')
FREEZE = '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}'
def pat(i): return re.compile(r'<style\b[^>]*\bid=["\']?' + re.escape(i) + r'["\']?[^>]*>.*?</style>', re.S | re.I)

def rewrite(html, css, where):
    found = [i for i in IDS if pat(i).search(html)]
    anchor = found[0] if where == 'first' else found[-1]
    tag = '<style id="av-site">' + css + '</style>'
    for i in found:
        html = pat(i).sub(lambda m: tag if i == anchor else '', html, count=1)
    return html, found

def grab(ctx, url, css=None, where='first', phone=False, menu=False):
    pg = ctx.new_page()
    info = {}
    def handle(route):
        if BLOCK.search(route.request.url):
            return route.abort()
        if route.request.resource_type == 'document' and css is not None:
            r = route.fetch(); html = r.text()
            new, found = rewrite(html, css, where); info['found'] = found
            return route.fulfill(response=r, body=new, headers={**r.headers, 'content-type': 'text/html; charset=UTF-8'})
        return route.continue_()
    pg.route('**/*', handle)
    pg.goto(url, wait_until='load', timeout=120000)
    pg.add_style_tag(content=FREEZE)
    h = pg.evaluate('document.documentElement.scrollHeight')
    for y in range(0, min(h, 12000), 700):
        pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(120)
    pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(1500)
    pg.evaluate("document.querySelectorAll('.cookieadmin_law_container,#cookieadmin_wrapper').forEach(e=>e.remove())")
    if menu:
        b = pg.locator('.tdb-mobile-menu-button:visible').first
        if b.count(): b.click(); pg.wait_for_timeout(1200)
    png = pg.screenshot(full_page=not menu)
    pg.close()
    return Image.open(io.BytesIO(png)).convert('RGB'), info

res = []
with sync_playwright() as p:
    br = p.chromium.launch()
    for phone in (False, True):
        kw = dict(p.devices['Pixel 7']) if phone else {'viewport': {'width': 1366, 'height': 900}}
        ctx = br.new_context(**kw, reduced_motion='reduce')
        for path in PAGES + (['/'] if phone else []):
            menu = phone and len([r for r in res if r['page'] == path and r['phone']]) == len(MERGED) * 2
            url = 'https://www.avoltium.in' + path
            try:
                a, _ = grab(ctx, url, phone=phone, menu=menu)
                a2, _ = grab(ctx, url, phone=phone, menu=menu)   # live vs live: noise floor
            except Exception as e:
                res.append({'page': path, 'phone': phone, 'error': str(e)[:200]}); continue
            noise = ImageChops.difference(a, a2) if a.size == a2.size else None
            nz = (sum(1 for v in noise.convert('L').getdata() if v > 16) if noise else -1)
            for mi, mfile in enumerate(MERGED):
                css = open(mfile).read()
                for where in ('first', 'last'):
                    b, info = grab(ctx, url, css=css, where=where, phone=phone, menu=menu)
                    if a.size != b.size:
                        d = -1; diffpx = None
                    else:
                        dd = ImageChops.difference(a, b).convert('L'); d = sum(1 for v in dd.getdata() if v > 16); diffpx = dd
                    name = f"{'M' if phone else 'D'}{'_menu' if menu else ''}_{re.sub(r'[^a-z0-9]+','_',path)[:40]}_{os.path.basename(mfile)}_{where}"
                    if d != 0:
                        a.save(f'{OUT}/{name}_live.png'); b.save(f'{OUT}/{name}_merged.png')
                        if diffpx is not None:
                            bbox = diffpx.point(lambda v: 255 if v > 16 else 0).getbbox()
                        else: bbox = None
                    else: bbox = None
                    r = {'page': path, 'phone': phone, 'menu': menu, 'css': os.path.basename(mfile), 'where': where, 'size_live': a.size, 'size_merged': b.size,
                         'diff_px': d, 'noise_px': nz, 'diff_box': bbox, 'blocks_found': info.get('found')}
                    res.append(r); print(json.dumps(r))
        ctx.close()
    br.close()
json.dump(res, open(f'{OUT}/compare.json', 'w'), indent=1)
