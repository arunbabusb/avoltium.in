"""Read-only: export every Code Snippet (name, active, scope, priority, code) and the live
HTML of sample pages, to OUTDIR. Changes nothing on the site."""
import json, os, sys, time, pathlib, requests
WP = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
auth = (os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"])
H = {"User-Agent": "Mozilla/5.0 (avoltium-css-audit)"}
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for _ in range(8):
    r = requests.get(f"{WP}/wp-json/code-snippets/v1/snippets", auth=auth, headers=H, timeout=60, params={"_ts": time.time()})
    try:
        d = r.json()
    except Exception:
        d = None
    if isinstance(d, list):
        break
    time.sleep(4)
else:
    raise SystemExit("no snippet list")
keep = [{k: s.get(k) for k in ("id", "name", "active", "scope", "priority", "code", "modified", "desc")} for s in d]
(out / "snippets.json").write_text(json.dumps(keep, indent=1))
print(len(keep), "snippets;", sum(1 for s in keep if s["active"]), "active")
for s in keep:
    if s["active"]:
        print(f"  {s['id']:>4} p{s.get('priority')} {s.get('scope')}  {len(s['code'] or ''):>7}  {s['name']}")
pages = ["/", "/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/", "/pump-power-calculator/",
         "/lcoh-calculator/", "/calculators/", "/free-courses/", "/learning-paths/", "/about/", "/contact/",
         "/category/technical-guides/", "/consulting/", "/news/"]
(out / "pages").mkdir(exist_ok=True)
for p in pages:
    r = requests.get(WP + p, headers=H, timeout=90)
    name = (p.strip("/").replace("/", "_") or "home")[:60]
    (out / "pages" / f"{name}.html").write_text(r.text)
    print(p, r.status_code, len(r.text))
