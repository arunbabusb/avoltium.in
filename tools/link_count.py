"""How many times each path is linked from a page: CHECK_URLS='URL path1 path2 ...'."""
import os, urllib.request
parts = os.environ["CHECK_URLS"].split(); u = parts[0]
h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
for p in parts[1:]: print("LINK", p, h.count(p))
