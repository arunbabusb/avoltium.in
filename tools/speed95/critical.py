"""Critical CSS: for each same-site stylesheet <link> in <head>, keep only the rules that real pages use
(Chrome rule-usage tracking, several page types, phone/tablet/laptop/wide, phone menu open). Read-only.
Writes out/critical.json {link id: css}."""
import json, re, subprocess
from playwright.sync_api import sync_playwright
SITE = 'https://www.avoltium.in'
PAGES = ['/', '/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/', '/2026/11/20/npsh-explained-how-to-avoid-pump-cavitation/',
         '/pump-power-calculator/', '/lcoh-calculator/', '/calculators/', '/free-courses/', '/learning-paths/', '/about/', '/consulting/', '/contact/', '/?s=pump']
ADS = re.compile(r'(googlesyndication|doubleclick|fundingchoices|googletagmanager|google-analytics|webpushr|adtrafficquality)')
VIEWS = [('phone', None), ('tablet', {'width': 820, 'height': 1180}), ('laptop', {'width': 1366, 'height': 900}), ('wide', {'width': 1920, 'height': 1080})]
sheets_by_id = {}   # link id -> {'url','text','ranges':set()}
with sync_playwright() as p:
    br = p.chromium.launch()
    extra = []
    for vname, vp in VIEWS:
        ctx = br.new_context(**(dict(p.devices['Pixel 7']) if vp is None else {'viewport': vp}))
        pages = PAGES + extra
        for path in pages:
            for menu in ((False, True) if vname == 'phone' and path in ('/', '/pump-power-calculator/') else (False,)):
                pg = ctx.new_page(); pg.route('**/*', lambda r: r.abort() if ADS.search(r.request.url) else r.continue_())
                cdp = ctx.new_cdp_session(pg); sheets = {}
                cdp.on('CSS.styleSheetAdded', lambda e: sheets.__setitem__(e['header']['styleSheetId'], e['header']))
                sep = '&' if '?' in path else '?'
                pg.goto(SITE + path + sep + 'avfix=0', wait_until='load', timeout=120000)   # first load fills the page cache
                cdp.send('DOM.enable'); cdp.send('CSS.enable'); cdp.send('CSS.startRuleUsageTracking'); sheets.clear()
                pg.goto(SITE + path + sep + 'avfix=0', wait_until='load', timeout=120000); pg.wait_for_timeout(2500)
                if vname == 'phone' and path == '/' and not menu and not extra:
                    extra = pg.evaluate("() => [...new Set([...document.querySelectorAll('a[href*=\"/category/\"]')].map(a => new URL(a.href).pathname))].slice(0, 2)")
                    print('category pages added', extra)
                if menu:
                    b = pg.locator('.tdb-mobile-menu-button:visible, .td-mobile-menu-button:visible').first
                    if b.count(): b.click(); pg.wait_for_timeout(1200)
                links = pg.evaluate("() => [...document.head.querySelectorAll('link[rel=stylesheet]')].map(l => [l.id, l.href, l.media])")
                href2id = {h: i for i, h, m in links if i and '://www.avoltium.in/' in h and (m in ('', 'all', 'screen'))}
                res = cdp.send('CSS.stopRuleUsageTracking')['ruleUsage']
                for sid, hd in sheets.items():
                    lid = href2id.get(hd.get('sourceURL', ''))
                    if not lid or '/litespeed/' not in hd.get('sourceURL', ''): continue
                    key = (lid, hd['sourceURL'])
                    if key not in sheets_by_id:
                        try: txt = cdp.send('CSS.getStyleSheetText', {'styleSheetId': sid})['text']
                        except Exception: continue
                        sheets_by_id[key] = {'url': hd['sourceURL'], 'text': txt, 'ranges': set()}
                    for r in res:
                        if r['styleSheetId'] == sid and r['used']:
                            sheets_by_id[key]['ranges'].add((int(r['startOffset']), int(r['endOffset'])))
                pg.close()
        ctx.close()
    br.close()
out = {}
for lid in sorted({k[0] for k in sheets_by_id}):
    vs = [dict(css=v['text'], ranges=sorted(v['ranges']), url=v['url']) for k, v in sheets_by_id.items() if k[0] == lid]
    r = subprocess.run(['node', 'tools/speed95/extract.js'], input=json.dumps(vs), capture_output=True, text=True, check=True)
    out[lid] = r.stdout
    print(f'CRIT {lid}: {len(vs)} versions, kept {len(r.stdout)} chars |', r.stderr.strip().replace(chr(10), ' | '))
json.dump(out, open('out/critical.json', 'w'))
print('CRITICAL TOTAL', sum(len(v) for v in out.values()), 'chars over', len(out), 'stylesheets')
