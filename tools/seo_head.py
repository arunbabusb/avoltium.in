"""What Rank Math and the theme put in each page's head, as a phone and as a laptop: title, description, canonical, robots, OG, schema, H1s."""
import json, os, re, urllib.request, html as H
UAS = {"mobile": "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0 Mobile Safari/537.36",
       "desktop": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0 Safari/537.36"}
def meta(h, attr, name):
    m = re.search(r'<meta[^>]+%s=["\']%s["\'][^>]*content=["\']([^"\']*)' % (attr, re.escape(name)), h, re.I) or \
        re.search(r'<meta[^>]+content=["\']([^"\']*)["\'][^>]*%s=["\']%s["\']' % (attr, re.escape(name)), h, re.I)
    return H.unescape(m.group(1)) if m else None
for u in os.environ["CHECK_URLS"].split():
    seen = {}
    for mode, ua in UAS.items():
        h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": ua}), timeout=60).read().decode("utf-8", "replace")
        title = re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I)
        canon = re.search(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\']([^"\']+)', h, re.I)
        types = []
        for blk in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', h, re.S | re.I):
            types += re.findall(r'"@type"\s*:\s*"([^"]+)"', blk)
        body = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", h, flags=re.S | re.I)
        h1 = [re.sub(r"<[^>]+>", "", x).strip()[:50] for x in re.findall(r"<h1[^>]*>(.*?)</h1>", body, re.S | re.I)]
        imgs = re.findall(r"<img\b[^>]*>", body, re.I)
        noalt = sum(1 for i in imgs if not re.search(r'\balt=["\'][^"\']+', i))
        d = meta(h, "name", "description") or ""
        info = {"title": H.unescape(title.group(1).strip()) if title else None, "title_len": len(H.unescape(title.group(1).strip())) if title else 0,
                "desc": d[:90], "desc_len": len(d), "canonical": canon.group(1) if canon else None,
                "robots": meta(h, "name", "robots"), "viewport": bool(meta(h, "name", "viewport")),
                "og_image": bool(meta(h, "property", "og:image")), "schema": sorted(set(types))[:12],
                "h1": h1, "imgs": len(imgs), "img_no_alt": noalt, "kb": len(h) // 1024}
        seen[mode] = info
    m, dk = seen["mobile"], seen["desktop"]
    diff = [k for k in ("title", "desc", "canonical", "robots", "schema") if m[k] != dk[k]]
    print("SEO", u.replace("https://www.avoltium.in", "") or "/", json.dumps(m, ensure_ascii=False))
    print("SEO   mobile-vs-desktop differences:", diff or "none")
