"""CSS rules on a page whose selector matches a pattern and that set a background: CHECK_URLS='URL PATTERN'."""
import os, re, urllib.request
u, pat = os.environ["CHECK_URLS"].split(maxsplit=1)
h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
for sel, body in re.findall(r"([^{}]{1,400})\{([^{}]*)\}", h):
    if re.search(pat, sel) and "background" in body:
        print("RULE", sel.strip()[-160:], "{", body.strip()[:140], "}")
