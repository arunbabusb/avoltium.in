"""Read-only: featured image sizes and formats, how the cookie box is shown, LiteSpeed image settings."""
import re, json, base64, os, requests
from playwright.sync_api import sync_playwright
SITE = 'https://www.avoltium.in'; H = {'User-Agent': 'Mozilla/5.0 (Linux; Android 14; Pixel 7) Chrome/131 Mobile'}
html = requests.get(SITE + '/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/', headers=H, timeout=60).text
m = re.search(r'<img\b[^>]*class="[^"]*entry-thumb[^>]*>', html, re.S)
tag = m.group(0) if m else ''
print('FEATURED TAG', re.sub(r'\s+', ' ', tag)[:1500])
for u in re.findall(r'(https://www\.avoltium\.in/wp-content/uploads/[^\s"\',]+\.(?:png|jpe?g|webp))', tag)[:8]:
    r = requests.head(u, headers=H, timeout=30); rw = requests.head(u + '.webp', headers=H, timeout=30)
    print('  IMG', u[-70:], r.status_code, r.headers.get('content-length'), r.headers.get('content-type'), '| .webp copy', rw.status_code, rw.headers.get('content-length'))
# cookie box
cs = re.search(r'<link[^>]+id=["\']cookieadmin-style-css["\'][^>]*href=["\']([^"\']+)', html)
if cs:
    css = requests.get(cs.group(1), headers=H, timeout=30).text
    print('COOKIE CSS rules for container:', [x[:200] for x in re.findall(r'[^}]*cookieadmin_law_container[^{]*\{[^}]*\}', css)][:8])
js_extra = re.search(r'id="cookieadmin_js-js-extra" src="data:text/javascript;base64,([^"]+)"', html)
if js_extra:
    t = base64.b64decode(js_extra.group(1)).decode('utf-8', 'replace')
    print('COOKIE POLICY keys', re.findall(r'"(cookieadmin_[a-z_]+)":', t)[:60])
    n = re.search(r'"cookieadmin_notice":"(.{0,300})', t); print('NOTICE TEXT start', n.group(1)[:300] if n else None)
jsu = re.search(r'id="cookieadmin_js-js" src="([^"]+)"', html)
if jsu:
    js = requests.get(jsu.group(1), headers=H, timeout=30).text
    for kw in ['cookieadmin_law_container', 'cookieadmin_notice', 'document.cookie', 'show(', 'display', 'DOMContentLoaded', 'jQuery', 'cookieadmin_consent']:
        i = js.find(kw); print('JS', kw, i, js[max(0, i - 150):i + 200].replace('\n', ' ') if i >= 0 else '')
# LiteSpeed image settings (read-only)
if os.environ.get('WP_USERNAME'):
    r = requests.get(SITE + '/wp-json/av/v1/tweaks', auth=(os.environ['WP_USERNAME'], os.environ['WP_APP_PASSWORD']), timeout=60, headers={'User-Agent': 'avoltium-deploy/1.0'})
    try:
        d = r.json(); ls = d.get('litespeed') or d
        print('LS IMAGE SETTINGS', json.dumps({k: v for k, v in (ls.items() if isinstance(ls, dict) else []) if re.search(r'img|media|webp|lazy|avif|vpi|lcp|preload', k)})[:2500])
    except Exception as e: print('tweaks read failed', r.status_code, e)
