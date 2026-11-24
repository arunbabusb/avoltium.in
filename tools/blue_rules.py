"""CSS rules (in the served HTML) that still use the old blues, plus where Webpushr's bell lives: CHECK_URLS='URL ...'."""
import os, re, urllib.request
BLUE = re.compile(r"#005689|#4db2ec|#0b4f8a|#1d6fd6|#2563eb|#3b82f6|#0ea5e9|#38bdf8|#60a5fa|#1e88e5|#2196f3", re.I)
for u in os.environ["CHECK_URLS"].split():
    h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
    print("====", u)
    seen = set()
    for sel, decl in re.findall(r"([^{}<>]{1,300})\{([^{}]*)\}", h):
        if BLUE.search(decl):
            key = sel.strip()[-110:]
            if key in seen: continue
            seen.add(key); print("  BLUE", key, "{", ";".join(d for d in decl.split(";") if BLUE.search(d))[:110], "}")
    for m in re.findall(r'<[^>]*(?:webpushr)[^>]*>', h)[:5]: print("  PUSH", m[:200])
