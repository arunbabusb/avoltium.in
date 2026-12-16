"""Fix 5: articles threw "Unexpected token '.'" because LiteSpeed minifies Google's subscribe script
(swg-basic.js, added by Site Kit on articles) into a copy that does not run. Tell LiteSpeed to leave
that one script alone, then check articles load with no script error; undo if anything is worse."""
import os, sys, json, time, requests
from playwright.sync_api import sync_playwright
WP = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
AUTH = (os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"]); H = {"User-Agent": "avoltium-deploy/1.0"}
ARTS = ['https://www.avoltium.in/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/',
        'https://www.avoltium.in/2026/11/20/npsh-explained-how-to-avoid-pump-cavitation/', 'https://www.avoltium.in/', 'https://www.avoltium.in/pump-power-calculator/']
def ls_set(val, dry=False):
    r = requests.post(f"{WP}/wp-json/av/v1/tweaks/ls", auth=AUTH, headers=H, timeout=120, json={"set": {"optm-js_exc": val}, "dry_run": dry}, params={'_ts': time.time()})
    print('ls', r.status_code, r.text[:400]); return r.json()
def check(tag):
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context()
        for u in ARTS:
            pg = ctx.new_page(); errs = []; js = []
            pg.on('pageerror', lambda e: errs.append(str(e)[:120])); pg.on('request', lambda r: js.append(r.url) if r.resource_type == 'script' else None)
            resp = pg.goto(u + f'?chk={time.time()}', wait_until='load', timeout=120000); pg.mouse.wheel(0, 300); pg.wait_for_timeout(4000)
            out[u[22:60]] = {'status': resp.status, 'errors': errs, 'swg': [x[:80] for x in js if 'swg' in x or '84bd6fed' in x]}
            pg.close()
        b.close()
    print(tag, json.dumps(out)); return out
cur = ls_set([], dry=True)['old'].get('optm-js_exc', [])
cur = cur if isinstance(cur, list) else (json.loads(cur) if str(cur).startswith('[') else [x for x in str(cur).split('\n') if x])
print('current js_exc', cur)
before = check('BEFORE')
if 'swg-basic.js' not in cur:
    ls_set(cur + ['swg-basic.js']); time.sleep(20)
after = check('AFTER')
worse = any(v['status'] != 200 for v in after.values()) or sum(len(v['errors']) for v in after.values()) > sum(len(v['errors']) for v in before.values())
if worse:
    print('WORSE - undoing'); ls_set(cur); sys.exit(1)
print('SWG FIX OK' if sum(len(v['errors']) for v in after.values()) == 0 else 'SWG FIX DID NOT CLEAR THE ERROR (kept, no harm)')
