"""Live CSS streamlining, one reversible stage per run, with a look check that undoes the stage
by itself if any page looks different afterwards.
  stage1  - switch off snippet 5 (av-readability): av-design-2026 already prints the same CSS
  stage2  - minify the CSS inside snippet 17 (av-design-2026); same rules, no comments/spaces
  revert1 / revert2 - undo"""
import os, sys, re, time, json, io, subprocess, pathlib, requests
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
WP = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
AUTH = (os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"])
CS = f"{WP}/wp-json/code-snippets/v1/snippets"
H = {"User-Agent": "avoltium-deploy/1.0"}
STAGE = sys.argv[1]
SITE = 'https://www.avoltium.in'
PAGES = ['/', '/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/', '/pump-power-calculator/', '/lcoh-calculator/',
         '/calculators/', '/free-courses/', '/learning-paths/', '/about/', '/consulting/', '/2026/11/20/npsh-explained-how-to-avoid-pump-cavitation/']
BLOCK = re.compile(r'(googlesyndication|doubleclick|fundingchoices|googletagmanager|google-analytics|webpushr|adtrafficquality)')
FREEZE = '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}'

def get(i):
    return requests.get(f"{CS}/{i}", auth=AUTH, timeout=60, headers=H).json()
def put(sn, **chg):
    payload = {"name": sn["name"], "code": sn["code"], "scope": sn.get("scope", "global"), "priority": sn.get("priority", 10), "active": sn.get("active", True)}
    payload.update(chg)
    r = requests.put(f"{CS}/{sn['id']}", auth=AUTH, json=payload, timeout=120, headers=H)
    if r.status_code not in (200, 201):
        raise SystemExit(f"update failed HTTP {r.status_code}: {r.text[:300]}")
    print("snippet", sn["id"], "updated; active =", r.json().get("active"))
def purge():
    try:
        r = requests.post(f"{WP}/wp-json/av/v1/purge", auth=AUTH, timeout=90, headers=H); print("purge", r.status_code)
    except Exception as e:
        print("purge failed", e)
    time.sleep(15)
def mini(css):
    return subprocess.run(['node', 'tools/css_streamline/minify.js'], input=css, capture_output=True, text=True, check=True).stdout

def shots(tag, transform=None):
    out = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        for phone in (False, True):
            ctx = br.new_context(**(dict(p.devices['Pixel 7']) if phone else {'viewport': {'width': 1366, 'height': 900}}), reduced_motion='reduce')
            for path in PAGES:
                pg = ctx.new_page()
                def handle(route):
                    if BLOCK.search(route.request.url): return route.abort()
                    if transform and route.request.resource_type == 'document':
                        r = route.fetch(); return route.fulfill(response=r, body=transform(r.text()), headers={**r.headers, 'content-type': 'text/html; charset=UTF-8'})
                    return route.continue_()
                pg.route('**/*', handle)
                resp = pg.goto(SITE + path, wait_until='load', timeout=120000)
                html = pg.content()
                pg.add_style_tag(content=FREEZE)
                h = pg.evaluate('document.documentElement.scrollHeight')
                for y in range(0, min(h, 14000), 700):
                    pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(100)
                pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(1500)
                pg.evaluate("document.querySelectorAll('.cookieadmin_law_container').forEach(e=>e.remove())")
                img = Image.open(io.BytesIO(pg.screenshot(full_page=True))).convert('RGB')
                ids = re.findall(r'<style[^>]*\bid="?(av[a-z0-9-]*)', html)
                out[(phone, path)] = (img, resp.status if resp else 0, ids, len(html))
                pg.close()
            ctx.close()
        br.close()
    return out

def diff(a, b):
    if a.size != b.size: return -1
    return sum(1 for v in ImageChops.difference(a, b).convert('L').getdata() if v > 16)

def do(stage):
    if stage == 'stage1':
        sn = get(5); assert 'av-readability' in sn['code']
        d = get(17)['code']; r = re.search(r'<style id="av-readability">\n(.*?)</style>', sn['code'], re.S).group(1).strip()
        assert r in d, "design-2026 no longer contains the readability CSS; stopping"
        put(sn, active=False)
    elif stage == 'revert1':
        put(get(5), active=True)
    elif stage == 'stage2':
        sn = get(17); code = sn['code']
        m = re.search(r'(<style id="av-design-2026">\n?)(.*?)(</style>)', code, re.S)
        css = m.group(2); new = mini(css)
        assert len(new) > 0.4 * len(css)
        pathlib.Path('out').mkdir(exist_ok=True); pathlib.Path('out/snippet17_before.php').write_text(code)
        put(sn, code=code[:m.start(2)] + new + '\n' + code[m.end(2):])
        print(f"design-2026 CSS {len(css)} -> {len(new)} chars")
    elif stage == 'revert2':
        put(get(17), code=pathlib.Path('backups/snippet17_design2026_before_minify_2026-12-16.php').read_text())
    else:
        raise SystemExit('unknown stage')

def undo_transform(stage, old):
    """In the test browser only: put back what the stage removed, so live-after and
    live-after-with-old-CSS show the same content and differ only by the stage."""
    if stage == 'stage1':
        block = '<style id="av-readability">\n' + old + '\n</style>'
        def t(html):
            m = re.search(r'<style\b[^>]*\bid=["\']?(av-home-a|av-design-2026)\b', html)
            return html[:m.start()] + block + html[m.start():] if m else html
    else:
        def t(html):
            return re.sub(r'(<style\b[^>]*\bid=["\']?av-design-2026["\']?[^>]*>)(.*?)(</style>)', lambda m: m.group(1) + '\n' + old + m.group(3), html, count=1, flags=re.S)
    return t

if STAGE.startswith('revert'):
    do(STAGE); purge(); sys.exit(0)
if STAGE == 'stage1':
    old = re.search(r'<style id="av-readability">\n(.*?)</style>', get(5)['code'], re.S).group(1)
else:
    old = re.search(r'<style id="av-design-2026">\n?(.*?)</style>', get(17)['code'], re.S).group(1)
do(STAGE); purge()
after = [shots('after%d' % i) for i in range(3)]; ref = [shots('ref%d' % i, undo_transform(STAGE, old)) for i in range(3)]
bad = []
for k in after[0]:
    st, ids, n = after[0][k][1:]
    pairs = [(diff(r[k][0], a[k][0]), i, j) for i, r in enumerate(ref) for j, a in enumerate(after)]
    best = min(pairs)[0] if all(p[0] >= 0 for p in pairs) else -1
    noise = max(diff(after[0][k][0], after[j][k][0]) for j in (1, 2))
    box = None
    if best != 0:
        dd = ImageChops.difference(ref[0][k][0], after[0][k][0]).convert('L').point(lambda v: 255 if v > 16 else 0) if ref[0][k][0].size == after[0][k][0].size else None
        box = dd.getbbox() if dd else None
        tag = ('M' if k[0] else 'D') + re.sub(r'[^a-z0-9]+', '_', k[1])[:30]
    ok = st == 200 and (best == 0 or (best > 0 and noise > 0 and best <= noise * 1.2))
    print(json.dumps({'phone': k[0], 'page': k[1], 'status': st, 'best_diff_px': best, 'noise_px': noise, 'box': box,
                      'html_kb_with_old': ref[0][k][3] // 1024, 'html_kb_now': n // 1024, 'ok': ok}))
    if not ok: bad.append(k)
if bad:
    print('LOOK CHANGED on', bad, '- undoing'); do('revert1' if STAGE == 'stage1' else 'revert2'); purge(); sys.exit(1)
print('STAGE OK', STAGE)
