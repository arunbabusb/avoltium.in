"""Colour rules from <style> blocks inside a page's content (calculators etc.)."""
import os, re, urllib.request
for u in os.environ["CHECK_URLS"].split():
    h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
    i = h.find("td-page-content")
    body = h[i:] if i >= 0 else h
    print("=====", u)
    for css in re.findall(r"<style[^>]*>(.*?)</style>", body, re.S | re.I):
        for sel, decl in re.findall(r"([^{}]{1,300})\{([^{}]*)\}", css):
            hits = re.findall(r"(?:background(?:-color|-image)?|color|border(?:-[a-z]+)*|box-shadow|fill|stroke|accent-color)\s*:\s*[^;]*(?:#[0-9a-fA-F]{3,8}|rgba?\([^)]*\)|gradient\([^;]*)", decl)
            if hits:
                print("RULE", sel.strip()[-90:], "|", " ; ".join(h.strip()[:90] for h in hits)[:330])
