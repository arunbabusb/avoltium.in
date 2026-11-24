"""All CSS rules in the served HTML whose selector matches a pattern, with every declaration: CHECK_URLS='URL PATTERN'."""
import os, re, urllib.request
u, pat = os.environ["CHECK_URLS"].split(maxsplit=1)
h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
for sel, decl in re.findall(r"([^{}<>]{1,300})\{([^{}]*)\}", h):
    if re.search(pat, sel): print("SEL", sel.strip()[-120:], "{", decl.strip()[:200], "}")
