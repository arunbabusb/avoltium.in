"""Lighthouse phone + desktop: accessibility failures with the offending elements, and what shifts the layout."""
import json, os, subprocess
from playwright.sync_api import sync_playwright
with sync_playwright() as p: chrome = p.chromium.executable_path
env = dict(os.environ, CHROME_PATH=chrome)
def nodes(audit, n=6):
    out = []
    for it in ((audit.get("details") or {}).get("items") or [])[:n]:
        nd = it.get("node") or {}
        for sub in ((it.get("subItems") or {}).get("items") or [])[:2]:
            nd = nd or sub.get("node") or {}
        out.append((nd.get("snippet") or json.dumps(it)[:160])[:200])
    return out
for n, u in enumerate(os.environ["CHECK_URLS"].split()):
    for mode in ("mobile", "desktop"):
        out = f"/tmp/lhd{n}{mode}.json"
        cmd = ["npx", "-y", "lighthouse@12", u, "--only-categories=performance,accessibility", "--output=json", f"--output-path={out}",
               "--quiet", "--chrome-flags=--headless=new --no-sandbox --disable-gpu"] + (["--preset=desktop"] if mode == "desktop" else [])
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=400)
        if r.returncode or not os.path.exists(out): print("LHD fail", mode, u, r.stderr[-200:]); continue
        lr = json.load(open(out)); a = lr["audits"]; c = lr["categories"]
        path = (u.split("//", 1)[1].split("/", 1) + [""])[1] or "/"
        print(f"== {mode} {path} perf {round(c['performance']['score']*100)} a11y {round(c['accessibility']['score']*100)} CLS {a['cumulative-layout-shift']['displayValue']}")
        for ref in c["accessibility"]["auditRefs"]:
            au = a.get(ref["id"], {})
            if ref.get("weight", 0) > 0 and au.get("score") is not None and au["score"] < 1:
                print(f"  A11Y {ref['id']}:")
                for s in nodes(au): print("     ", s)
        for k in ("layout-shifts", "layout-shift-elements"):
            if k in a:
                for it in ((a[k].get("details") or {}).get("items") or [])[:6]:
                    nd = it.get("node") or {}
                    print(f"  SHIFT {k} score={it.get('score') or it.get('cumulativeLayoutShiftMainFrame')} {(nd.get('snippet') or '')[:220]}")
                    for sub in ((it.get("subItems") or {}).get("items") or [])[:3]:
                        print("       cause:", json.dumps(sub)[:220])
