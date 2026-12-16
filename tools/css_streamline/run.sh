#!/usr/bin/env bash
set -u
npm install --silent --prefix tools/css_streamline csso@5 >/dev/null 2>&1
export NODE_PATH=$PWD/tools/css_streamline/node_modules
python tools/css_streamline/compare.py out/compare
