#!/usr/bin/env bash
set -eu
python tools/speedfix/jsexc_fix.py
sleep 20
python tools/speedfix/swg.py
