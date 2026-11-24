"""Every <img> (and other tag) referencing a file name: CHECK_URLS='URL NAME'."""
import os, re, urllib.request
u, name = os.environ["CHECK_URLS"].split()[:2]
h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14; Pixel 7) Mobile"}), timeout=60).read().decode("utf-8", "replace")
for m in re.finditer(r"<[a-z]+[^>]*" + re.escape(name) + r"[^>]*>", h):
    print("TAG", re.sub(r"\s+", " ", m.group(0))[:400])
print("COUNT", h.count(name))
