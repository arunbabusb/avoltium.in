"""First part of each page's content markup (styles removed): CHECK_URLS='URL ...'."""
import os, re, urllib.request
for u in os.environ["CHECK_URLS"].split():
    h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
    i = h.find("td-page-content"); body = re.sub(r"<style.*?</style>", "", h[i:i + 60000], flags=re.S)
    print("====", u); print(re.sub(r"\s+", " ", body)[:1100])
    print("  IDS", re.findall(r'<(?:div|section|main)[^>]*\bid="([^"]+)"', body)[:12])
