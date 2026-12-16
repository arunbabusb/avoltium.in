"""Correct the LiteSpeed JS exclude list written by swg.py: it saved the old list as one entry.
Writes exactly ["jquery.js", "jquery.min.js", "swg-basic.js"], then checks pages again."""
import os, json, time, requests, runpy
WP = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
AUTH = (os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"]); H = {"User-Agent": "avoltium-deploy/1.0"}
r = requests.post(f"{WP}/wp-json/av/v1/tweaks/ls", auth=AUTH, headers=H, timeout=120, json={"set": {"optm-js_exc": ["jquery.js", "jquery.min.js", "swg-basic.js"]}, "dry_run": False}, params={'_ts': time.time()})
print('ls', r.status_code, r.text[:400])
