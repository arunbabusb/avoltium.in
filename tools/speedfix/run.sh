#!/usr/bin/env bash
set -eu
python tools/speedfix/jsexc_fix.py
sleep 20
python - <<'PY'
import os, time, requests
WP = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
r = requests.post(f"{WP}/wp-json/av/v1/tweaks/ls", auth=(os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"]), headers={"User-Agent": "avoltium-deploy/1.0"}, timeout=120, json={"set": {"optm-js_exc": []}, "dry_run": True}, params={'_ts': time.time()})
print('VERIFY', r.text[:300])
PY
