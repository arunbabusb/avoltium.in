"""Fonts a page asks for: Google Fonts links/imports and the font-family values used inside the page content."""
import os, re, urllib.request
from collections import Counter
for u in os.environ["CHECK_URLS"].split():
    h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
    print("====", u)
    for m in sorted(set(re.findall(r"fonts\.googleapis\.com/css2?\?[^\"' )]+", h))): print("  GFONT", m[:200])
    i = h.find("td-page-content"); body = h[i:h.find("td-footer", i) if h.find("td-footer", i) > 0 else None] if i > 0 else ""
    c = Counter(x.strip()[:70] for x in re.findall(r"font-family\s*:\s*([^;}\"]+)", body))
    for k, v in c.most_common(8): print(f"  CONTENT font-family x{v}: {k}")
