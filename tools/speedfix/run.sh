#!/usr/bin/env bash
set -eu
python - <<'PY'
import os, time, json, requests
WP = (os.environ.get("WP_URL") or "https://www.avoltium.in").rstrip("/")
r = requests.get(f"{WP}/wp-json/av/v1/tweaks/lsinfo", auth=(os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"]), headers={"User-Agent": "avoltium-deploy/1.0"}, timeout=120, params={'_ts': time.time()})
print('LSINFO', r.status_code, r.text[:1500])
PY
