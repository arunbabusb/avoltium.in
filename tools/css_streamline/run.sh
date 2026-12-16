#!/usr/bin/env bash
set -u
mkdir -p out
python - <<'PY'
import requests, re
h = requests.get('https://www.avoltium.in/', headers={'User-Agent': 'Mozilla/5.0 Chrome/131'}, timeout=90).text
head = h.split('</head>')[0]
print('== head order')
for m in re.finditer(r'<(style|link|script)\b([^>]*)>', head):
    a = m.group(2); i = re.search(r'id=["\']?([^"\' >]+)', a); hr = re.search(r'(href|src)=["\']?([^"\' >]+)', a)
    print(m.group(1), i.group(1) if i else '-', (hr.group(2)[:90] if hr else ''))
PY
python tools/css_streamline/compare.py out/compare tools/css_streamline/av-site.min.css tools/css_streamline/av-site.safe.css
