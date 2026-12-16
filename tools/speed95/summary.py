import json, glob, os, sys, statistics as st
d = sys.argv[1]; rows = {}
for f in sorted(glob.glob(d + '/*.json')):
    try: j = json.load(open(f))
    except Exception: continue
    k = os.path.basename(f).rsplit('__', 1)[0]; rows.setdefault(k, []).append(j)
for k, js in rows.items():
    a = lambda j, n: j['audits'][n]['numericValue']
    sc = [round(j['categories']['performance']['score'] * 100) for j in js]
    med = lambda n: round(st.median(a(j, n) for j in js), 2)
    print(f"LH {k}: scores {sc} median {st.median(sc)} | FCP {med('first-contentful-paint')/1000:.2f}s LCP {med('largest-contentful-paint')/1000:.2f}s TBT {med('total-blocking-time'):.0f}ms CLS {med('cumulative-layout-shift')} SI {med('speed-index')/1000:.2f}s TTFB {med('server-response-time'):.0f}ms KB {med('total-byte-weight')/1024:.0f}")
    j = sorted(js, key=lambda j: j['categories']['performance']['score'])[len(js)//2]
    au = j['audits']
    lcp = au.get('largest-contentful-paint-element', {}).get('details', {}).get('items', [{}])
    try: print('   LCP element:', lcp[0]['items'][0]['node']['snippet'][:140])
    except Exception: pass
    try:
        ph = lcp[1]['items'] if len(lcp) > 1 else []
        print('   LCP phases:', {p.get('phase'): round(p.get('timing', 0)) for p in ph})
    except Exception: pass
    for n in ['render-blocking-resources', 'render-blocking-insight', 'unused-css-rules', 'unused-javascript', 'uses-responsive-images', 'modern-image-formats', 'offscreen-images', 'unminified-css', 'unminified-javascript', 'uses-text-compression', 'server-response-time', 'redirects', 'font-display', 'font-display-insight', 'uses-rel-preconnect', 'prioritize-lcp-image', 'lcp-discovery-insight', 'third-party-summary', 'third-parties-insight', 'bootup-time', 'mainthread-work-breakdown', 'dom-size', 'dom-size-insight', 'total-byte-weight', 'uses-long-cache-ttl', 'cache-insight', 'network-dependency-tree-insight', 'legacy-javascript', 'duplicated-javascript']:
        x = au.get(n)
        if not x or x.get('score') in (1, None) and n not in ('third-party-summary',): continue
        det = x.get('details', {}) or {}
        items = det.get('items', [])[:4]
        sav = det.get('overallSavingsMs') or x.get('metricSavings')
        print(f"   - {n} (score {x.get('score')}) {x.get('displayValue','')} savings {sav}")
        for it in items:
            if isinstance(it, dict):
                u = it.get('url') or (it.get('entity') if isinstance(it.get('entity'), str) else (it.get('entity') or {}).get('text') if isinstance(it.get('entity'), dict) else '') or ''
                print('       ', str(u)[:110], {kk: round(v) for kk, v in it.items() if isinstance(v, (int, float)) and kk in ('wastedBytes', 'wastedMs', 'totalBytes', 'blockingTime', 'transferSize', 'mainThreadTime', 'total')})
