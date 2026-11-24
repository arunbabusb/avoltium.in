"""Class names of the elements wrapping the first <img> whose src contains NAME: CHECK_URLS='URL NAME'."""
import os, re, urllib.request
u, name = os.environ["CHECK_URLS"].split()[:2]
h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 14; Pixel 7) Mobile"}), timeout=60).read().decode("utf-8", "replace")
i = h.find(name); j = h.rfind("<img", 0, i)
print("IMG", re.sub(r"\s+", " ", h[j:h.find(">", j) + 1])[:400])
seg = h[max(0, j - 3000):j]
for m in re.findall(r"<(div|figure|span|a)\b[^>]*class=\"?([^\">]+)", seg)[-8:]: print("PARENT", m[0], m[1][:110])
