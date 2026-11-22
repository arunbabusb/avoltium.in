"""Is each site up? DNS, status, time, server headers, and the start of the body."""
import socket, time, urllib.request, ssl
SITES = ["https://www.avoltium.in/", "https://www.techjobs360.com/", "https://www.avoltium.in/wp-login.php",
         "https://www.techjobs360.com/wp-json/", "https://www.avoltium.in/wp-json/"]
for host in ("www.avoltium.in", "avoltium.in", "www.techjobs360.com", "techjobs360.com"):
    try:
        print("DNS", host, sorted({a[4][0] for a in socket.getaddrinfo(host, 443)}))
    except Exception as e:
        print("DNS", host, "FAIL", e)
for u in SITES:
    t = time.time()
    try:
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (uptime check)"})
        with urllib.request.urlopen(req, timeout=45) as r:
            body = r.read(400).decode("utf-8", "replace")
            h = r.headers
            print(f"{u} HTTP {r.status} {time.time()-t:.1f}s server={h.get('server')} x-litespeed-cache={h.get('x-litespeed-cache')} | {body[:160]!r}")
    except urllib.error.HTTPError as e:
        print(f"{u} HTTP {e.code} {time.time()-t:.1f}s server={e.headers.get('server')} | {e.read(300).decode('utf-8','replace')[:200]!r}")
    except Exception as e:
        print(f"{u} FAIL {time.time()-t:.1f}s {type(e).__name__}: {e}")
