"""Read-only: LiteSpeed settings, plugins, the article's scripts before LiteSpeed bundles them, and server timings."""
import os, re, json, time, socket, subprocess, requests
WP = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
AUTH = (os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"]); H = {"User-Agent": "avoltium-deploy/1.0"}
d = requests.get(f"{WP}/wp-json/av/v1/tweaks", auth=AUTH, headers=H, timeout=120, params={'_ts': time.time()}).json()
ls = d.get('litespeed', {})
print('PLUGINS', json.dumps(d.get('plugins')))
print('THEME', d.get('theme'), '| SERVER', d.get('server'))
for k in sorted(ls):
    if re.match(r'(optm|cache|cdn|media|object|esi|guest|qc|api)', k) and not isinstance(ls[k], (list, dict)) or k in ('optm-js_exc', 'optm-js_defer_exc', 'optm-css_exc', 'optm-ucss_exc', 'optm-js_delay_inc', 'cdn-mapping', 'cache-exc'):
        print('LS', k, '=', json.dumps(ls[k])[:200])
art = 'https://www.avoltium.in/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/'
raw = requests.get(art + '?LSCWP_CTRL=before_optm', headers={'User-Agent': 'Mozilla/5.0 Chrome/131'}, timeout=90).text
print('BEFORE_OPTM size', len(raw), 'has litespeed/js combined:', '/litespeed/js/' in raw)
for m in re.finditer(r'<script\b([^>]*)>(.*?)</script>', raw, re.S | re.I):
    attrs, body = m.group(1), m.group(2)
    if re.search(r'module|news\.google|swg|subscribe|import\.meta|import\(', attrs + body[:4000]):
        src = re.search(r'src=["\']([^"\']+)', attrs)
        print('SCRIPT', attrs.strip()[:200], '| src', src.group(1)[:150] if src else '-', '| body', body.strip()[:200].replace('\n', ' '))
print('== server timings (from a GitHub runner in the US)')
ip = socket.gethostbyname('www.avoltium.in'); print('IP', ip)
try:
    print('RDNS', socket.gethostbyaddr(ip)[0])
except Exception as e:
    print('RDNS none', e)
for u in ['https://www.avoltium.in/', art, 'https://www.avoltium.in/pump-power-calculator/', 'https://www.avoltium.in/wp-content/uploads/2026/11/avoltium-logo-300.png']:
    for i in range(3):
        out = subprocess.run(['curl', '-s', '-o', '/dev/null', '-A', 'Mozilla/5.0 Chrome/131', '-w', '%{http_code} dns %{time_namelookup} connect %{time_connect} tls %{time_appconnect} ttfb %{time_starttransfer} total %{time_total} size %{size_download}', u], capture_output=True, text=True).stdout
        print('TIME', u[22:70], out)
    hd = subprocess.run(['curl', '-sI', '-A', 'Mozilla/5.0 Chrome/131', u], capture_output=True, text=True).stdout
    print('   ', ' | '.join(l.strip() for l in hd.splitlines() if re.match(r'(?i)(x-litespeed|server|cache-control|x-qc|cf-|age|x-turbo|platform|alt-svc|content-encoding)', l)))
out = subprocess.run(['curl', '-s', '-o', '/dev/null', '-w', '%{time_connect}', 'https://www.techjobs360.com/'], capture_output=True, text=True).stdout
print('compare: connect time to techjobs360 (Cloudflare)', out)
