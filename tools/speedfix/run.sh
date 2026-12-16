#!/usr/bin/env bash
set -eu
python tools/speedfix/run.py probe
python tools/speedfix/run.py fonts preview
