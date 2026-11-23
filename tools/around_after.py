"""Print N characters before and after the first match of a marker: CHECK_URLS='URL MARKER'."""
import os, urllib.request
u, mark = os.environ["CHECK_URLS"].split(maxsplit=1)
mark = mark.replace("%20", " ")
h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
i = h.find(mark)
after = int(os.environ.get("AFTER", "200")) if False else 1800
print("AROUND", i, h[i: i + after] if i >= 0 else "not found")
