"""Build calc_print.php (a Code Snippet) from calc_print.src.php and calculators/_print.js.

Run this, then install with site_tweaks.py snippet
{"name": "Avoltium calculators print sheet", "file": "calc_print.php", ...}.
"""
import re
from pathlib import Path

HERE = Path(__file__).parent
js = (HERE / "calculators" / "_print.js").read_text().rstrip()
if re.search(r"^\s*JS\b", js, re.M):
    raise SystemExit("_print.js: contains the nowdoc end marker")
src = (HERE / "calc_print.src.php").read_text()
(HERE / "calc_print.php").write_text(src.replace("__PRINT_JS__", js))
print("calc_print.php written")
