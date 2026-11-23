"""Lighthouse on phone AND desktop: performance, SEO, accessibility, best practices, plus the failing SEO/a11y audits."""
import json, os, subprocess
from playwright.sync_api import sync_playwright
with sync_playwright() as p: chrome = p.chromium.executable_path
env = dict(os.environ, CHROME_PATH=chrome)
CATS = "performance,seo,accessibility,best-practices"
for n, u in enumerate(os.environ["CHECK_URLS"].split()):
    for mode in ("mobile", "desktop"):
        out = f"/tmp/lhf{n}{mode}.json"
        cmd = ["npx", "-y", "lighthouse@12", u, f"--only-categories={CATS}", "--output=json", f"--output-path={out}",
               "--quiet", "--chrome-flags=--headless=new --no-sandbox --disable-gpu"]
        if mode == "desktop":
            cmd.append("--preset=desktop")
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=400)
        if r.returncode or not os.path.exists(out):
            print("LHF fail", mode, u, r.stderr[-200:]); continue
        lr = json.load(open(out)); a = lr["audits"]; c = lr["categories"]
        path = (u.split("//", 1)[1].split("/", 1) + [""])[1] or "/"
        sc = {k: round((c[k]["score"] or 0) * 100) for k in c}
        v = {k.split("-")[0][:5]: a[k]["displayValue"].replace(" ", "") for k in ("largest-contentful-paint", "total-blocking-time", "cumulative-layout-shift") if k in a}
        print(f"LHF {mode:7} {path[:60]:60} perf {sc.get('performance')} seo {sc.get('seo')} a11y {sc.get('accessibility')} bp {sc.get('best-practices')} {json.dumps(v)}")
        for cat in ("seo", "accessibility"):
            fails = [ref["id"] for ref in c[cat]["auditRefs"] if ref.get("weight", 0) > 0 and (a.get(ref["id"], {}).get("score") is not None) and a[ref["id"]]["score"] < 1]
            if fails: print(f"LHF   {cat} fails: {', '.join(fails)}")
