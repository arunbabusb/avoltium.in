"""Public signs of QUIC.cloud on each site: response headers, CCSS/UCSS in the HTML, WebP images."""
import os, re, urllib.request
ACCEPT = "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8"
UA = "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 Chrome/136.0 Mobile Safari/537.36"
for u in os.environ["CHECK_URLS"].split():
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA, "Accept": ACCEPT}), timeout=60)
        h = r.read().decode("utf-8", "replace")
    except Exception as exc:
        print("====", u, "ERROR", exc); continue
    print("====", u, r.status, len(h))
    for k, v in r.headers.items():
        if re.match(r"(server|x-litespeed|x-qc|x-lsadc|alt-svc|vary|cf-|x-cache|via|x-turbo|x-hcdn|platform)", k, re.I):
            print(f"  HDR {k}: {v[:90]}")
    print("  HTML litespeed-ccss:", "litespeed-ccss" in h, "| ucss:", "/litespeed/ucss/" in h or "litespeed-ucss" in h,
          "| css async:", 'rel="preload" data-asynced' in h or "data-asynced" in h,
          "| lqip:", "data-placeholder-resp" in h, "| quic.cloud refs:", h.count("quic.cloud"))
    imgs = re.findall(r'(?:src|srcset|data-src)="([^"]+\.(?:jpe?g|png|webp|avif))', h)
    ext = {}
    for i in imgs: e = i.rsplit(".", 1)[-1].lower(); ext[e] = ext.get(e, 0) + 1
    print("  IMG types in HTML:", ext)
    up = [i for i in imgs if "/wp-content/uploads/" in i and i.lower().endswith((".jpg", ".jpeg", ".png"))][:1]
    for i in up:
        try:
            q = urllib.request.urlopen(urllib.request.Request(i, headers={"User-Agent": UA, "Accept": "image/avif,image/webp,*/*"}), timeout=60)
            q.read(); print(f"  IMG fetch {i[-60:]} -> {q.headers.get('content-type')} vary={q.headers.get('vary','-')} qc={q.headers.get('x-qc-cache','-')}")
            w = urllib.request.urlopen(urllib.request.Request(i + ".webp", headers={"User-Agent": UA}), timeout=60)
            w.read(); print(f"  WEBP twin exists: {i[-40:]}.webp -> {w.status} {w.headers.get('content-type')}")
        except Exception as exc:
            print("  IMG/WEBP check:", str(exc)[:80])
