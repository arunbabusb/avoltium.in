"""Install the first-screen styles fix in preview (?avfix=1 only), check the finished look is the same on
10 pages x phone/laptop, then Lighthouse ?avfix=0 vs ?avfix=1 (mobile and desktop, 3 runs each).
Mode 'live' also switches it on for visitors after the look check. Any look difference: switched off."""
import os, sys, json, time, subprocess, statistics as st, requests
sys.path.insert(0, 'tools/speedfix'); sys.path.insert(0, 'tools/speed95')
import run as R, critsnippet as C
mode = sys.argv[1] if len(sys.argv) > 1 else 'preview'
crit = json.load(open('out/critical.json'))
def install(live):
    ex = next((s for s in R.listing() if s['name'] == C.NAME), None)
    payload = {"name": C.NAME, "code": C.code(live, crit), "scope": "global", "priority": 10, "active": True}
    r = (requests.put(f"{R.CS}/{ex['id']}", auth=R.AUTH, json=payload, timeout=120, headers=R.H) if ex
         else requests.post(R.CS, auth=R.AUTH, json=payload, timeout=120, headers=R.H))
    if r.status_code not in (200, 201): raise SystemExit(f'install failed {r.status_code} {r.text[:300]}')
    j = r.json(); print('snippet', j.get('id'), 'live' if live else 'preview', 'active', j.get('active'), 'code chars', len(payload['code']))
    if not j.get('active'): raise SystemExit('snippet not active (PHP error?)')
def off():
    ex = next((s for s in R.listing() if s['name'] == C.NAME), None)
    if ex:
        requests.put(f"{R.CS}/{ex['id']}", auth=R.AUTH, json={**{k: ex[k] for k in ('name', 'code', 'scope', 'priority')}, 'active': False}, timeout=120, headers=R.H)
        print('switched off', ex['id'])
    R.purge()
def lh(url, preset, n=3):
    sc, fcp, lcp, cls = [], [], [], []
    for i in range(n):
        f = '/tmp/lh.json'
        cmd = ['npx', '-y', 'lighthouse@12', url, '--only-categories=performance', '--output=json', f'--output-path={f}', '--quiet', '--chrome-flags=--headless=new --no-sandbox']
        if preset == 'desktop': cmd.insert(4, '--preset=desktop')
        subprocess.run(cmd, capture_output=True)
        try: j = json.load(open(f)); a = j['audits']
        except Exception: continue
        sc.append(round(j['categories']['performance']['score'] * 100)); fcp.append(a['first-contentful-paint']['numericValue']); lcp.append(a['largest-contentful-paint']['numericValue']); cls.append(a['cumulative-layout-shift']['numericValue'])
    if not sc: return 'failed'
    return f"scores {sc} median {st.median(sc)} FCP {st.median(fcp)/1000:.2f}s LCP {st.median(lcp)/1000:.2f}s CLS {max(cls):.3f}"

install(live=False); R.purge()
# does each full stylesheet still load and apply with the fix?
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(viewport={'width': 1366, 'height': 900})
    pg = ctx.new_page(); raw = []
    pg.on('response', lambda r: raw.append(r.text()) if r.request.resource_type == 'document' and r.status == 200 else None)
    pg.goto(R.SITE + '/about/?avfix=1&r=' + str(int(time.time() * 1000)), wait_until='load'); pg.wait_for_timeout(3000)
    h = raw[0] if raw else ''; k = h.find('td-theme-css')
    print('RAW TAG AROUND td-theme-css:', h[max(0, k - 200):k + 400].replace('\n', ' ')[:900])
    print('LINKS AFTER LOAD', json.dumps(pg.evaluate("() => [...document.querySelectorAll('link[rel=stylesheet]')].map(l => [l.id, l.media, !!l.sheet, l.href.slice(-40)])"))[:1500])
    br.close()
# finished look: same on every page? (R.compare uses ?avfix=0 vs ?avfix=1 with a fresh token)
if mode in ('diag', 'preview', 'live'):
    subprocess.run([sys.executable, 'tools/speed95/diag_look.py'])
if mode == 'diag': off(); sys.exit(0)
bad = R.compare('crit')
if bad:
    print('re-checking', bad, 'once with fresh loads')
    keep = R.PAGES; R.PAGES = sorted({b[1] for b in bad}); again = R.compare('crit'); R.PAGES = keep
    bad = [b for b in bad if b in again]
if bad:
    print('LOOK DIFFERS on', bad, '- switching the fix off'); off(); sys.exit(1)
print('LOOK SAME on all pages')
# layout shift with the fix, phone
with sync_playwright() as p:
    br = p.chromium.launch(); ctx = br.new_context(**p.devices['Pixel 7'])
    for path in R.PAGES[:6]:
        pg = ctx.new_page(); tok = str(int(time.time() * 1000))
        pg.goto(R.SITE + path + '?avfix=1&r=' + tok, wait_until='load'); pg.wait_for_timeout(2000)
        cls = pg.evaluate("() => new Promise(res => { let v = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) v += e.value; }).observe({type: 'layout-shift', buffered: true}); setTimeout(() => res(v), 300); })")
        print('layout shift with fix', path, round(cls, 4)); pg.close()
    br.close()
tok = str(int(time.time()))
for path in ['/', '/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/', '/pump-power-calculator/', '/free-courses/']:
    for v in ('0', '1'):
        u = f"{R.SITE}{path}?avfix={v}&r={tok}"
        for _ in range(2): requests.get(u, headers={'User-Agent': 'Mozilla/5.0 (Linux; Android 14; Pixel 7) Chrome/131 Mobile'}, timeout=60)
        for preset in ('mobile', 'desktop'):
            print(f"LH {path} {preset} fix={v}: {lh(u, preset)}", flush=True)
if mode == 'live':
    install(live=True); R.purge()
    with sync_playwright() as p:
        br = p.chromium.launch(); ctx = br.new_context()
        for path in R.PAGES:
            _, i = R.load(ctx, R.SITE + path)
            print('live check', path, i['status'], i['errors'][:2])
            if i['status'] != 200: off(); raise SystemExit('page not 200 after going live; switched off')
        br.close()
    print('LIVE OK')
