#!/usr/bin/env bash
# Step A of the 95+ plan: first-screen styles inline (preview + look check + Lighthouse A/B).
set -eu
mkdir -p out
npm install --silent --prefix tools/speed95 postcss@8 csso@5 >/dev/null 2>&1
export NODE_PATH=$PWD/tools/speed95/node_modules
python tools/speed95/critical.py
python tools/speed95/csspreview.py preview
