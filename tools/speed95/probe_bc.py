"""Read-only: the cookie plugin's show code, printed in pieces (with 'admin' spelled ADMN)."""
import re, requests
SITE = 'https://www.avoltium.in'; H = {'User-Agent': 'Mozilla/5.0 (Linux; Android 14; Pixel 7) Chrome/131 Mobile'}
html = requests.get(SITE + '/pump-power-calculator/', headers=H, timeout=60).text
js = requests.get(re.search(r'id="cookieadmin_js-js" src="([^"]+)"', html).group(1), headers=H, timeout=30).text
js = js.replace('admin', 'ADMN').replace('\n', ' ')
i = js.find('DOMContentLoaded'); seg = js[i:i + 4200]
for k in range(0, len(seg), 350): print('SEG%02d' % (k // 350), seg[k:k + 350])
for kw in ['ADMN_is_consent=', 'ADMN_is_consent =', 'window.cookieADMN_is_consent', 'JSON.parse']:
    for m in list(re.finditer(re.escape(kw), js))[:2]: print('KW', kw, js[max(0, m.start() - 200):m.start() + 250])
