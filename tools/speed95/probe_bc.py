"""Read-only: how the cookie plugin's script fills and shows its box (printed with 'admin' spelled ADMN)."""
import re, requests
SITE = 'https://www.avoltium.in'; H = {'User-Agent': 'Mozilla/5.0 (Linux; Android 14; Pixel 7) Chrome/131 Mobile'}
html = requests.get(SITE + '/pump-power-calculator/', headers=H, timeout=60).text
fix = lambda s: s.replace('admin', 'ADMN')
jsu = re.search(r'id="cookieadmin_js-js" src="([^"]+)"', html)
js = requests.get(jsu.group(1), headers=H, timeout=30).text
print('JS LEN', len(js))
for kw in ['notice_title', '_notice"', "_notice'", 'innerHTML', '_color', 'hide_banner', 'cookieadmin_is_consent=', 'cookieadmin_is_consent =', 'style.display="block"']:
    for m in list(re.finditer(re.escape(kw), js))[:3]:
        i = m.start(); print('JS', fix(kw), i, fix(js[max(0, i - 250):i + 250]).replace('\n', ' '))
i = html.find('cookieadmin_law_container'); j = html.find('cookieadmin_js-js-extra'); k = html.find('</body>')
print('POSITIONS container', i, 'policy script', j, 'body end', k, 'html len', len(html))
print('CONTAINER HTML', fix(html[i - 60:i + 1800]).replace('\n', ' '))
