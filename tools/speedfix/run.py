"""One speed fix per run: install in preview, compare ?avfix=0 vs ?avfix=1 in a real browser
(look + what loads), and only if the look is identical switch it on for visitors and purge.
Usage: run.py KEY preview|live|off   Also: run.py probe (read-only investigation)."""
import os, sys, re, time, json, io, subprocess, requests
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
sys.path.insert(0, os.path.dirname(__file__)); import snippets as S
WP = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
AUTH = (os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"])
CS = f"{WP}/wp-json/code-snippets/v1/snippets"; H = {"User-Agent": "avoltium-deploy/1.0"}
SITE = 'https://www.avoltium.in'
PAGES = ['/', '/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/', '/pump-power-calculator/', '/lcoh-calculator/',
         '/calculators/', '/free-courses/', '/learning-paths/', '/about/', '/consulting/', '/2026/11/20/npsh-explained-how-to-avoid-pump-cavitation/']
ADS = re.compile(r'(googlesyndication|doubleclick|fundingchoices|googletagmanager|google-analytics|webpushr|adtrafficquality)')
FREEZE = '*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}'

def listing():
    for _ in range(8):
        r = requests.get(CS, auth=AUTH, timeout=60, headers=H, params={"_ts": time.time()})
        try:
            d = r.json()
            if isinstance(d, list): return d
        except Exception: pass
        time.sleep(4)
    raise SystemExit('no snippet list')
def install(key, live):
    name = S.SNIPPETS[key][0]; ex = next((s for s in listing() if s['name'] == name), None)
    payload = {"name": name, "code": S.code(key, live), "scope": "global", "priority": 10, "active": True}
    r = requests.put(f"{CS}/{ex['id']}", auth=AUTH, json=payload, timeout=120, headers=H) if ex else requests.post(CS, auth=AUTH, json=payload, timeout=120, headers=H)
    if r.status_code not in (200, 201): raise SystemExit(f'install failed {r.status_code} {r.text[:300]}')
    print('snippet', r.json().get('id'), name, 'live' if live else 'preview', 'active', r.json().get('active'))
def off(key):
    name = S.SNIPPETS[key][0]; ex = next((s for s in listing() if s['name'] == name), None)
    if ex:
        requests.put(f"{CS}/{ex['id']}", auth=AUTH, json={**{k: ex[k] for k in ('name', 'code', 'scope', 'priority')}, 'active': False}, timeout=120, headers=H); print('switched off', ex['id'])
def purge():
    try: print('purge', requests.post(f"{WP}/wp-json/av/v1/purge", auth=AUTH, timeout=90, headers=H).status_code)
    except Exception as e: print('purge failed', e)
    time.sleep(15)

def load(ctx, url, block_ads=True, interact=False):
    pg = ctx.new_page(); reqs = []; errs = []
    pg.on('request', lambda r: reqs.append(r.url))
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    if block_ads: pg.route('**/*', lambda r: r.abort() if ADS.search(r.request.url) else r.continue_())
    resp = pg.goto(url, wait_until='load', timeout=120000); pg.wait_for_timeout(2500)
    early = list(reqs)
    info = {'status': resp.status if resp else 0, 'early_ad_requests': sum(1 for u in early if ADS.search(u)),
            'font_css': [u[:80] for u in early if 'fonts.googleapis.com/css' in u], 'errors': errs[:5],
            'fonts_used': pg.evaluate("() => [...new Set([...document.querySelectorAll('body *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&e.offsetParent!==null).map(e=>getComputedStyle(e).fontFamily.split(',')[0].replace(/[\"']/g,'').trim()))]")}
    if interact:
        pg.mouse.wheel(0, 400); pg.wait_for_timeout(4000)
        info['ad_requests_after_scroll'] = sum(1 for u in reqs if ADS.search(u))
        info['ins_count'] = pg.evaluate("document.querySelectorAll('ins.adsbygoogle').length")
        pg.close(); return None, info
    pg.add_style_tag(content=FREEZE)
    h = pg.evaluate('document.documentElement.scrollHeight')
    for y in range(0, min(h, 14000), 700):
        pg.evaluate(f'window.scrollTo(0,{y})'); pg.wait_for_timeout(100)
    pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(1200)
    pg.evaluate("document.querySelectorAll('.cookieadmin_law_container').forEach(e=>e.remove())")
    img = Image.open(io.BytesIO(pg.screenshot(full_page=True))).convert('RGB'); pg.close()
    return img, info
def diff(a, b):
    if a.size != b.size: return -1
    return sum(1 for v in ImageChops.difference(a, b).convert('L').getdata() if v > 16)

def compare(key):
    bad = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for phone in (False, True):
            ctx = br.new_context(**(dict(p.devices['Pixel 7']) if phone else {'viewport': {'width': 1366, 'height': 900}}), reduced_motion='reduce')
            for path in PAGES:
                rnd = str(int(time.time() * 1000)); u0 = SITE + path + '?avfix=0&r=' + rnd; u1 = SITE + path + '?avfix=1&r=' + rnd
                A = [load(ctx, u0) for _ in range(2)]; B = [load(ctx, u1) for _ in range(2)]
                best = min(diff(a[0], b[0]) for a in A for b in B); noise = diff(A[0][0], A[1][0])
                ok = B[0][1]['status'] == 200 and (best == 0 or (best > 0 and noise > 0 and best <= noise * 1.2))
                beh = {}
                if key == 'ads':
                    _, i0 = load(ctx, u0, block_ads=False); _, i1 = load(ctx, u1, block_ads=False, interact=True)
                    beh = {'ad_requests_before_touch_without_fix': i0['early_ad_requests'], 'with_fix': i1['early_ad_requests'], 'after_scroll_with_fix': i1.get('ad_requests_after_scroll'), 'ins': i1.get('ins_count'), 'errors': i1['errors']}
                    ok = ok and i1['early_ad_requests'] <= 3 and (i1.get('ad_requests_after_scroll') or 0) >= i0['early_ad_requests'] - 3
                if key == 'fonts':
                    beh = {'font_css_without': A[0][1]['font_css'], 'font_css_with': B[0][1]['font_css'], 'fonts_used_with_fix': B[0][1]['fonts_used'], 'fonts_used_without': A[0][1]['fonts_used']}
                print(json.dumps({'phone': phone, 'page': path, 'best_diff': best, 'noise': noise, 'ok': ok, **beh}))
                if not ok: bad.append((phone, path))
            ctx.close()
        br.close()
    return bad

def probe():
    with sync_playwright() as p:
        br = p.chromium.launch(); ctx = br.new_context(viewport={'width': 1366, 'height': 900})
        for path in PAGES:
            pg = ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append({'msg': str(e)[:160], 'stack': (getattr(e, 'stack', '') or '')[:300]}))
            pg.on('console', lambda m: errs.append({'console': m.text[:200], 'loc': m.location}) if m.type == 'error' else None)
            pg.goto(SITE + path, wait_until='load', timeout=120000); pg.wait_for_timeout(3000)
            if errs: print(path, json.dumps(errs)[:1500])
            pg.close()
        # find inline scripts that fail to parse
        pg = ctx.new_page(); pg.goto(SITE + PAGES[1], wait_until='domcontentloaded')
        bad = pg.evaluate("""() => [...document.querySelectorAll('script:not([src])')].filter(s=>!s.type||/javascript|litespeed/.test(s.type)).map((s,i)=>{try{new Function(s.textContent);return null}catch(e){const t=s.textContent; const m=/line (\\d+)/.exec(e.stack||''); return {i, id:s.id, type:s.type, err:e.message, len:t.length, head:t.trim().slice(0,300), around: (function(){ for (let k=0;k<t.length;k+=200){ try{ new Function(t.slice(0,k+200)); }catch(x){ if(!/Unexpected end|missing|Unterminated|Invalid or unexpected/.test(x.message)) return t.slice(Math.max(0,k-150),k+250);} } return ''; })()}}}).filter(Boolean)""")
        print('UNPARSABLE INLINE SCRIPTS', json.dumps(bad)[:3000])
        h = pg.evaluate("""() => { const out = []; document.querySelectorAll('*').forEach(e => { for (const a of e.attributes) { if (/^on/i.test(a.name)) { try { new Function(a.value); } catch (x) { out.push({tag: e.tagName, attr: a.name, val: a.value.slice(0, 200), err: x.message}); } } } }); return out; }""")
        print('BAD HANDLER ATTRIBUTES', json.dumps(h)[:2000])
        srcs = pg.evaluate("() => [...document.querySelectorAll('script[src],script[data-src]')].map(s => s.src || s.getAttribute('data-src')).filter(u => u && u.includes('avoltium.in'))")
        for u in srcs:
            try:
                t = requests.get(u, timeout=30, headers=H).text
                r = pg.evaluate("(t) => { try { new Function(t); return null; } catch (e) { return e.message; } }", t)
                if r: print('BAD EXTERNAL SCRIPT', u[:120], r)
            except Exception as e:
                print('fetch fail', u[:80], e)
        for u in srcs:
            if '84bd6fed' in u or '100c27d6' in u:
                t = requests.get(u, timeout=30, headers=H).text
                open('/tmp/ls.js', 'w').write(t)
                r = subprocess.run(['node', '--check', '/tmp/ls.js'], capture_output=True, text=True)
                m = re.search(r':(\d+)', r.stderr); print('NODE CHECK', u[-50:], r.stderr[:600].replace('\n', ' | '))
                if m:
                    ln = int(m.group(1)); lines = t.split('\n'); col = re.search(r'\n( *)\^', r.stderr)
                    c = len(col.group(1)) if col else 0; L = lines[ln-1]; print('AROUND', repr(L[max(0,c-400):c+200]))
        rs = pg.evaluate("() => [...document.querySelectorAll('script')].map(s => (s.type||'') + ' ' + (s.id||'') + ' ' + ((s.src||s.getAttribute('data-src')||'').slice(0,60)) + ' ' + s.textContent.trim().slice(0,60)).filter(x => /litespeed|data:/.test(x)).slice(0,10)")
        print('LS SCRIPTS', json.dumps(rs))
        br.close()

if __name__ == '__main__':
    key = sys.argv[1]
    if key == 'probe': probe(); sys.exit(0)
    mode = sys.argv[2]
    if mode == 'off': off(key); purge(); sys.exit(0)
    install(key, live=False)
    bad = compare(key)
    if bad:
        print('PREVIEW DIFFERS on', bad, '- switching the fix off'); off(key); sys.exit(1)
    print('PREVIEW OK', key)
    if mode == 'live':
        install(key, live=True); purge()
        with sync_playwright() as p:
            br = p.chromium.launch(); ctx = br.new_context()
            for path in PAGES:
                _, i = load(ctx, SITE + path, block_ads=False)
                print('live check', path, i['status'], 'early ad requests', i['early_ad_requests'], 'font css', len(i['font_css']), 'errors', i['errors'][:2])
                if i['status'] != 200: off(key); purge(); raise SystemExit('page not 200 after going live; switched off')
            br.close()
        print('LIVE OK', key)
