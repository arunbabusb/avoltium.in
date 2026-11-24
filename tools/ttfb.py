"""Time to first byte and LiteSpeed cache status, three requests per URL (phone and desktop user agents)."""
import os, time, urllib.request
UAS = {"phone": "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 Chrome/136.0 Mobile Safari/537.36",
       "laptop": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/136.0 Safari/537.36"}
for u in os.environ["CHECK_URLS"].split():
    for name, ua in UAS.items():
        row = []
        for i in range(3):
            t = time.time(); r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": ua}), timeout=60)
            r.read(1); ttfb = time.time() - t; r.read()
            row.append(f"{ttfb*1000:>5.0f}ms {r.headers.get('x-litespeed-cache', '-'):<5}")
            time.sleep(1)
        print(f"TTFB {name:<6} {u[-48:]:<48} | " + " | ".join(row) + f" | cc={r.headers.get('cache-control','-')[:40]} vary={r.headers.get('vary','-')[:30]}")
