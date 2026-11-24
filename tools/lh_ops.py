"""Phone Lighthouse: metrics, top opportunities, render-blocking files, third parties by cost, biggest downloads."""
import json, os, subprocess
from playwright.sync_api import sync_playwright
with sync_playwright() as p: chrome = p.chromium.executable_path
env = dict(os.environ, CHROME_PATH=chrome)
for n, u in enumerate(os.environ["CHECK_URLS"].split()):
    out = f"/tmp/lho{n}.json"
    subprocess.run(["npx", "-y", "lighthouse@12", u, "--only-categories=performance", "--output=json", f"--output-path={out}", "--quiet",
                    "--chrome-flags=--headless=new --no-sandbox --disable-gpu"], env=env, capture_output=True, text=True, timeout=400)
    if not os.path.exists(out): print("OPS fail", u); continue
    lr = json.load(open(out)); a = lr["audits"]
    print(f"== {u} perf {round(lr['categories']['performance']['score']*100)} | FCP {a['first-contentful-paint']['displayValue']} LCP {a['largest-contentful-paint']['displayValue']} TBT {a['total-blocking-time']['displayValue']} SI {a['speed-index']['displayValue']}")
    ops = [(v.get("details", {}).get("overallSavingsMs", 0) or 0, k, v.get("displayValue", "")) for k, v in a.items() if (v.get("details") or {}).get("type") == "opportunity"]
    for ms, k, dv in sorted(ops, reverse=True)[:7]:
        if ms > 50: print(f"  OPP {k:<32} save ~{int(ms)} ms {dv}")
    for it in ((a.get("render-blocking-resources") or {}).get("details") or {}).get("items", [])[:8]:
        print(f"  BLOCK {int(it.get('wastedMs', 0)):>5} ms {it['url'][-90:]}")
    for it in sorted(((a.get("third-party-summary") or {}).get("details") or {}).get("items", []), key=lambda x: -x.get("blockingTime", 0))[:8]:
        ent = it.get("entity"); ent = ent.get("text") if isinstance(ent, dict) else ent
        print(f"  3P {str(ent)[:28]:<28} block {int(it.get('blockingTime', 0)):>5} ms  {int(it.get('transferSize', 0)/1024):>5} KB")
    reqs = ((a.get("network-requests") or {}).get("details") or {}).get("items", [])
    for it in sorted(reqs, key=lambda x: -x.get("transferSize", 0))[:8]:
        print(f"  BIG {int(it.get('transferSize', 0)/1024):>5} KB {it.get('resourceType','')[:6]:<6} {it['url'][-90:]}")
    lcp = (((a.get("largest-contentful-paint-element") or {}).get("details") or {}).get("items") or [{}])[0]
    try: print("  LCP-EL", json.dumps(lcp["items"][0]["node"]["snippet"])[:160])
    except Exception: pass
