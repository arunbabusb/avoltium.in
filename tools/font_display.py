"""How fonts are declared in the served page: Google Fonts URLs, @import lines and font-display values per family."""
import os, re, urllib.request
from collections import Counter
for u in os.environ["CHECK_URLS"].split():
    h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/136.0 Safari/537.36"}), timeout=60).read().decode("utf-8", "replace")
    print("====", u, len(h))
    for m in sorted(set(re.findall(r"fonts\.googleapis\.com/css2?\?[^\"' )]+", h))): print("  URL", m[:180])
    for m in re.findall(r"@import[^;]{0,200};", h)[:5]: print("  IMPORT", m[:200])
    c = Counter()
    for blk in re.findall(r"@font-face\s*\{([^}]*)\}", h):
        fam = (re.search(r"font-family\s*:\s*([^;]+)", blk) or [0, "?"])[1].strip()[:30]
        disp = (re.search(r"font-display\s*:\s*([^;]+)", blk) or [0, "(none)"])[1].strip()
        c[(fam, disp)] += 1
    for (fam, disp), n in c.most_common(20): print(f"  FACE {fam:<32} display={disp:<10} x{n}")
    for m in sorted(set(re.findall(r'<link[^>]+(?:litespeed/css|\.css)[^>]*>', h)))[:8]: print("  CSS", re.sub(r"\s+", " ", m)[:160])
