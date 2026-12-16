"""Read-only: rest of the cookie plugin's show code, how consent is read, what the policy script holds."""
import re, requests, base64
SITE = 'https://www.avoltium.in'; H = {'User-Agent': 'Mozilla/5.0 (Linux; Android 14; Pixel 7) Chrome/131 Mobile'}
html = requests.get(SITE + '/pump-power-calculator/', headers=H, timeout=60).text
fix = lambda s: s.replace('admin', 'ADMN')
js = requests.get(re.search(r'id="cookieadmin_js-js" src="([^"]+)"', html).group(1), headers=H, timeout=30).text
i = js.find('for(data in cookieadmin_policy)'); print('SHOWCODE', fix(js[i:i + 1600]))
print('START', fix(js[:700]))
for m in re.finditer(r'cookieadmin_is_consent', html): print('HTML is_consent at', m.start(), fix(html[max(0, m.start() - 300):m.start() + 300]).replace('\n', ' ')); break
t = base64.b64decode(re.search(r'id="cookieadmin_js-js-extra" src="data:text/javascript;base64,([^"]+)"', html).group(1)).decode('utf-8', 'replace')
print('POLICY SCRIPT len', len(t), 'starts', fix(t[:60]), 'vars', [fix(x) for x in re.findall(r'var (\w+)\s*=', t)], 'ends', fix(t[-80:]))
print('IDS/CLASSES IN CONTAINER', sorted(set(fix(x) for x in re.findall(r'(?:id|class)="(cookieadmin[^"]*)"', html))))
