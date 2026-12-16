"""Print design snippets (allowlist) to the log as base64 gzip, after a secret scan. Read-only."""
import json, sys, re, base64, gzip
ALLOW = {5, 17, 19, 22, 23, 24, 25, 27, 28, 29, 31, 32, 33, 35, 36}
KEYPAT = re.compile(r'(AIza[0-9A-Za-z_\-]{20,}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|xox[bp]-[A-Za-z0-9-]{10,}|(?i:api[_-]?key|secret|password|token)\s*[=:>]+\s*["\'][^"\']{8,}["\'])')
d = json.load(open(sys.argv[1]))
out = {}
for s in d:
    if s["id"] in ALLOW:
        code = s["code"] or ""
        hits = KEYPAT.findall(code)
        if hits:
            print("SKIP", s["id"], "possible secret"); continue
        out[s["id"]] = {k: s[k] for k in ("name", "active", "scope", "priority")} | {"code": code}
blob = base64.b64encode(gzip.compress(json.dumps(out).encode())).decode()
print("DUMPSTART")
for i in range(0, len(blob), 4000):
    print("D:" + blob[i:i + 4000])
print("DUMPEND")
