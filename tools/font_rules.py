"""CSS rules inside page content that name a font: CHECK_URLS='URL ...' (font name in FONT env or 'Inter|--font-family')."""
import os, re, urllib.request
pat = re.compile(r"Inter|--font-family|var\(--font")
for u in os.environ["CHECK_URLS"].split():
    h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
    i = h.find('<div class="td-page-content'); body = h[i:] if i > 0 else h
    print("====", u)
    for sel, decl in re.findall(r"([^{}<>]{1,200})\{([^{}]*)\}", body):
        if pat.search(decl): print("  RULE", sel.strip()[-90:], "{", decl.strip()[:150], "}")
