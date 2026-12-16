#!/usr/bin/env bash
set -eu
python tools/css_streamline/export.py out/export >/dev/null
python tools/css_streamline/dump.py out/export/snippets.json
