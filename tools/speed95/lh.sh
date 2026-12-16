#!/usr/bin/env bash
# Lighthouse x3 per page and device; prints medians and what costs points. Read-only.
set -u
OUT=out/lh; mkdir -p $OUT
PAGES=(https://www.avoltium.in/ https://www.avoltium.in/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/ https://www.avoltium.in/pump-power-calculator/ https://www.avoltium.in/free-courses/)
for u in "${PAGES[@]}"; do
  slug=$(echo "$u" | sed -E 's#https?://(www\.)?avoltium\.in/##; s#[^a-zA-Z0-9]+#_#g' | cut -c1-40); [ -z "$slug" ] && slug=home
  for mode in mobile desktop; do for run in 1 2 3; do
    P=""; [ $mode = desktop ] && P="--preset=desktop"
    npx -y lighthouse@12 "$u" $P --only-categories=performance --output=json --output-path=$OUT/${slug}__${mode}__${run}.json --quiet --chrome-flags="--headless=new --no-sandbox" >/dev/null 2>&1 || echo "lighthouse failed $u $mode"
  done; done
done
python3 tools/speed95/summary.py $OUT
