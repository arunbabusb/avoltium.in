"""Read-only look check. Each page is drawn as live, and again with a change applied only inside this
test browser; screenshots are compared pixel by pixel. Variants:
  drop   - the duplicate av-readability block removed (av-design-2026 already starts with the same CSS)
  minify - drop, plus every Avoltium style block minified on its own (comments/spaces out, same rules)"""
import re, sys, os, json, io, subprocess, hashlib
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
PAGES = ['/', '/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/', '/pump-power-calculator/', '/lcoh-calculator/',
         '/electrolyzer-calculator/', '/calculators/', '/free-courses/', '/learning-paths/', '/about/', '/contact/', '/consulting/',
         '/2026/11/20/npsh-explained-how-to-avoid-pump-cavitation/', '/category/pumps-valves/']
BLOCK = re.compile(r'(googlesyndication|doubleclick|fundingchoices|googletagmanager|google-analytics|webpushr|adtrafficquality)')
FREEZE = '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}'
AVSTYLE = re.compile(r'(<style\b[^>]*\bid=["\']?(av-[a-z0-9-]+|avx-[a-z0-9-]+|avp-[a-z0-9-]+|avs-css)["\']?[^>]*>)(.*?)(</style>)', re.S | re.I)
cache = {}; stats = {}
def mini(css):
    k = hashlib.md5(css.encode()).hexdigest()
    if k not in cache:
        cache[k] = subprocess.run(['node', 'tools/css_streamline/minify.js'], input=css, capture_output=True, text=True, check=True).stdout
    return cache[k]
def transform(html, variant):
    html = re.sub(r'<style\b[^>]*\bid=["\']?av-readability["\']?[^>]*>.*?</style>', '', html, count=1, flags=re.S | re.I)
    if variant == 'minify':
        def rep(m):
            new = mini(m.group(3)); stats[m.group(2)] = (len(m.group(3)), len(new)); return m.group(1) + new + m.group(4)
        html = AVSTYLE.sub(rep, html)
    return html
def grab(ctx, url, variant=None, menu=False):
    pg = ctx.new_page()
    def handle(route):
        if BLOCK.search(route.request.url): return route.abort()
        if route.request.resource_type == 'document' and variant:
            r = route.fetch(); return route.fulfill(response=r, body=transform(r.text(), variant), headers={**r.headers, 'content-type': 'text/html; charset=UTF-8'})
        return route.continue_()
    pg.route('**/*', handle)
    pg.goto(url, wait_until='load', timeout=120000)
    pg.add_style_tag(content=FREEZE)
    h = pg.evaluate('document.documentElement.scrollHeight')
    for y in range(0, min(h, 14000), 700):
        pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(100)
    pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(1500)
    pg.evaluate("document.querySelectorAll('.cookieadmin_law_container').forEach(e=>e.remove())")
    if menu:
        b = pg.locator('.tdb-mobile-menu-button:visible').first
        if b.count(): b.click(); pg.wait_for_timeout(1200)
    png = pg.screenshot(full_page=not menu); pg.close()
    return Image.open(io.BytesIO(png)).convert('RGB')
def diff(a, b):
    if a.size != b.size: return -1, None
    d = ImageChops.difference(a, b).convert('L').point(lambda v: 255 if v > 16 else 0)
    return sum(1 for v in d.getdata() if v), d.getbbox()
res = []
with sync_playwright() as p:
    br = p.chromium.launch()
    for phone in (False, True):
        ctx = br.new_context(**(dict(p.devices['Pixel 7']) if phone else {'viewport': {'width': 1366, 'height': 900}}), reduced_motion='reduce')
        combos = [(x, False) for x in PAGES] + ([('/', True), ('/pump-power-calculator/', True)] if phone else [])
        for path, menu in combos:
            url = 'https://www.avoltium.in' + path
            try:
                a = grab(ctx, url, menu=menu); a2 = grab(ctx, url, menu=menu)
                noise, _ = diff(a, a2)
                for v in ('drop', 'minify'):
                    b = grab(ctx, url, v, menu=menu); n, box = diff(a, b)
                    if n:
                        tag = f"{'M' if phone else 'D'}{'menu' if menu else ''}_{re.sub(r'[^a-z0-9]+','_',path)[:40]}_{v}"
                        a.save(f'{OUT}/{tag}_live.png'); b.save(f'{OUT}/{tag}_test.png')
                    r = {'page': path, 'phone': phone, 'menu': menu, 'variant': v, 'diff_px': n, 'noise_px': noise, 'box': box, 'h': a.size[1]}
                    res.append(r); print(json.dumps(r))
            except Exception as e:
                print(json.dumps({'page': path, 'phone': phone, 'error': str(e)[:200]}))
        ctx.close()
    br.close()
print('MINIFY_STATS', json.dumps(stats))
json.dump(res, open(f'{OUT}/compare.json', 'w'), indent=1)
