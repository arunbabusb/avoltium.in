"""Print N characters before and after the first match of a marker: CHECK_URLS='URL MARKER'."""
import os, urllib.request
u, mark = os.environ["CHECK_URLS"].split(maxsplit=1)
mark = mark.replace("%20", " ")
h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
i = h.find(mark)
print("AROUND", i, h[max(0, i - 1400): i + 200] if i >= 0 else "not found")
