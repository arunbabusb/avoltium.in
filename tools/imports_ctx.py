"""Each @import of Google Fonts in a page, with the id of the <style> block it sits in."""
import os, re, urllib.request
u = os.environ["CHECK_URLS"].split()[0]
h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
for m in re.finditer(r"@import url\(\"?https://fonts\.googleapis[^)]*\)", h):
    st = h.rfind("<style", 0, m.start()); tag = h[st:h.find(">", st) + 1]
    print("IMP", m.group(0)[-60:], "| in", tag[:120], "| at", m.start())
print("HAS optional:", "display=optional" in h, "| av-readability:", 'id="av-readability"' in h or "id=av-readability" in h)
