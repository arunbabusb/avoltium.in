#!/usr/bin/env bash
# Step C of the 95+ plan: cookie box shown sooner (preview checks, then live with auto-undo).
set -eu
mkdir -p out
python tools/speed95/cookiefix.py live
