"""Print the raw HTML around a marker (env MARK) on a page, with long URLs shortened."""
import os, re, urllib.request
parts = os.environ["CHECK_URLS"].split(); U = parts[0]; MARK = parts[1] if len(parts) > 1 else "tj360-ad-slot"
html = urllib.request.urlopen(urllib.request.Request(U, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
for m in list(re.finditer(re.escape(MARK), html))[:4]:
    seg = html[max(0, m.start() - 60): m.start() + 700]
    print("----", m.start()); print(re.sub(r"https?://[^\"' ]{40,}", "URL", seg))
