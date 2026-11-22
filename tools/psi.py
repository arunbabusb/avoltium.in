"""Phone speed via Google PageSpeed Insights (free API, no key): score, Core Web Vitals, top fixes."""
import json, os, time, urllib.parse, urllib.request
for u in os.environ["CHECK_URLS"].split():
    q = urllib.parse.urlencode({"url": u, "strategy": "mobile", "category": "performance"})
    for attempt in range(3):
        try:
            d = json.loads(urllib.request.urlopen("https://www.googleapis.com/pagespeedonline/v5/runPagespeed?" + q, timeout=180).read()); break
        except Exception as e:
            print("PSI retry", u, e); time.sleep(20); d = None
    if not d: continue
    lr = d["lighthouseResult"]; a = lr["audits"]
    m = {k: a[k]["displayValue"] for k in ("first-contentful-paint", "largest-contentful-paint", "total-blocking-time", "cumulative-layout-shift", "speed-index") if k in a}
    field = {k: v.get("category") for k, v in (d.get("loadingExperience", {}).get("metrics") or {}).items()}
    print("PSI", u, "score", round(lr["categories"]["performance"]["score"] * 100), json.dumps(m), "field:", json.dumps(field))
    ops = sorted([(v.get("details", {}).get("overallSavingsMs", 0) or 0, k, v.get("title"), v.get("displayValue", "")) for k, v in a.items()
                  if v.get("details", {}).get("type") == "opportunity" and (v.get("score") or 1) < 0.9], reverse=True)[:6]
    for ms, k, t, dv in ops: print("PSI  fix", int(ms), "ms", k, "|", dv)
    lcp = a.get("largest-contentful-paint-element", {}).get("details", {}).get("items", [])
    if lcp:
        try: print("PSI  lcp-el", json.dumps(lcp[0]["items"][0]["node"].get("snippet", ""))[:220])
        except Exception: print("PSI  lcp-el", json.dumps(lcp)[:220])
    for k in ("third-party-summary", "bootup-time"):
        it = a.get(k, {}).get("details", {}).get("items", [])[:4]
        print("PSI ", k, json.dumps([(i.get("entity", {}).get("text") if isinstance(i.get("entity"), dict) else i.get("entity") or i.get("url", "")[-50:], int(i.get("blockingTime", i.get("total", 0)))) for i in it]))
