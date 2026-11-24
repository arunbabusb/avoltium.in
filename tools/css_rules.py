"""All CSS rules whose selector matches a pattern, plus the first matching HTML element: CHECK_URLS='URL PATTERN'."""
import os, re, urllib.request
u, pat = os.environ["CHECK_URLS"].split(maxsplit=1)
h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
for sel, body in re.findall(r"([^{}]{1,400})\{([^{}]*)\}", h):
    if re.search(pat, sel) and re.search(r"position|height|padding|bottom|top|display|absolute|transform", body):
        print("RULE", sel.strip()[-150:], "{", body.strip()[:200], "}")
i = h.find('td_module_flex_2')
print("HTML", re.sub(r"\s+", " ", h[i - 60:i + 1700]) if i > 0 else "none")
