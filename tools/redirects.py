"""Show each redirect hop (status, Location, time) for phone and desktop user agents, plus the Lighthouse view."""
import json, os, http.client, time, urllib.parse
UAS = {"phone": "Mozilla/5.0 (Linux; Android 11; moto g power (2022)) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36 Chrome-Lighthouse",
       "desktop": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"}
for u in os.environ["CHECK_URLS"].split():
    for name, ua in UAS.items():
        cur, hops = u, []
        for _ in range(8):
            pu = urllib.parse.urlsplit(cur); t = time.time()
            c = http.client.HTTPSConnection(pu.netloc, timeout=30)
            c.request("GET", (pu.path or "/") + ("?" + pu.query if pu.query else ""), headers={"User-Agent": ua, "Accept": "text/html"})
            r = c.getresponse(); r.read()
            hops.append(f"{r.status} {int((time.time()-t)*1000)}ms {cur[-60:]} cache={r.getheader('x-litespeed-cache')} {('-> ' + r.getheader('Location')) if r.getheader('Location') else ''}")
            if r.status in (301, 302, 303, 307, 308) and r.getheader("Location"):
                cur = urllib.parse.urljoin(cur, r.getheader("Location"))
            else: break
        print("RD", name, " | ".join(hops))
