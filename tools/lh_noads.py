"""Like lh.py, but with ad and analytics scripts blocked, so the score shows the site itself.

Ad auctions vary run to run (0.2-0.9 s of blocking time on avoltium.in in
one evening), which hides the effect of a site change. Use this to compare
before/after; use lh.py for what a real visitor gets."""
import json, os, subprocess
from playwright.sync_api import sync_playwright
with sync_playwright() as p: chrome = p.chromium.executable_path
env = dict(os.environ, CHROME_PATH=chrome)
for n, u in enumerate(os.environ["CHECK_URLS"].split()):
    out = f"/tmp/lh{n}.json"
    r = subprocess.run(["npx", "-y", "lighthouse@12", u, "--only-categories=performance", "--output=json", f"--output-path={out}", "--quiet", "--blocked-url-patterns=*googlesyndication.com*", "--blocked-url-patterns=*doubleclick.net*", "--blocked-url-patterns=*googletagmanager.com*", "--blocked-url-patterns=*fundingchoicesmessages*", "--blocked-url-patterns=*adtrafficquality*", "--blocked-url-patterns=*google-analytics.com*",
                        "--chrome-flags=--headless=new --no-sandbox --disable-gpu"], env=env, capture_output=True, text=True, timeout=400)
    if r.returncode or not os.path.exists(out): print("LH fail", u, r.stderr[-300:]); continue
    lr = json.load(open(out)); a = lr["audits"]
    m = {k.split('-')[0] + k.split('-')[-1][:4]: a[k]["displayValue"] for k in ("first-contentful-paint", "largest-contentful-paint", "total-blocking-time", "cumulative-layout-shift", "speed-index") if k in a}
    print("LH", (u.split("//",1)[1].split("/",1)+[""])[1] or "/", "score", round((lr["categories"]["performance"]["score"] or 0) * 100), json.dumps(m))
    ops = sorted([((v.get("metricSavings") or {}).get("LCP", 0) + (v.get("metricSavings") or {}).get("FCP", 0) + (v.get("details") or {}).get("overallSavingsMs", 0), k, v.get("displayValue", ""))
                  for k, v in a.items() if (v.get("score") is not None and v.get("score") < 0.9) and (v.get("details") or {}).get("type") in ("opportunity", "table")], reverse=True)[:7]
    for ms, k, dv in ops: print("LH  fix", int(ms), k, "|", dv)
    print("LH  redirect-items", json.dumps([(i.get("url"), int(i.get("wastedMs", 0))) for i in ((a.get("redirects") or {}).get("details") or {}).get("items", [])])[:600])
    nr = ((a.get("network-requests") or {}).get("details") or {}).get("items", [])
    print("LH  docs", json.dumps([(i.get("url")[-90:], i.get("statusCode"), int(i.get("networkRequestTime", 0))) for i in nr if i.get("resourceType") == "Document" or "vary" in i.get("url", "")][:8]))
    print("LH  final", lr.get("finalDisplayedUrl"), "| main", lr.get("mainDocumentUrl"), "| ua", lr.get("environment", {}).get("networkUserAgent", "")[-40:])
    try: print("LH  lcp-el", a["largest-contentful-paint-element"]["details"]["items"][0]["items"][0]["node"]["snippet"][:200])
    except Exception: pass
    for k in ("third-party-summary", "bootup-time", "render-blocking-resources"):
        it = ((a.get(k) or {}).get("details") or {}).get("items", [])[:5]
        print("LH ", k, json.dumps([((i.get("entity") or {}).get("text") if isinstance(i.get("entity"), dict) else (i.get("entity") or i.get("url", "")[-45:]), int(i.get("blockingTime", i.get("total", i.get("wastedMs", 0))) or 0)) for i in it]))
    cls = ((a.get("layout-shifts") or {}).get("details") or {}).get("items", [])[:3]
    for i in cls: print("LH  shift", round(i.get("score", 0), 3), (i.get("node") or {}).get("snippet", "")[:120])
