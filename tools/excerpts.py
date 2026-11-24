"""Stored vs shown excerpts: for recent posts, print the excerpt WordPress returns and flag ones ending mid-word."""
import json, re, html, urllib.request
u = "https://avoltium.in/wp-json/wp/v2/posts?per_page=50&_fields=id,title,excerpt,date"
for p in json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()):
    ex = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", p["excerpt"]["rendered"]))).strip()
    flag = "OK " if re.search(r"[.!?…\]]$", ex) else "CUT"
    print(f"EX {flag} {p['id']} {p['date'][:10]} len={len(ex):>3} | {html.unescape(p['title']['rendered'])[:45]:<45} | ...{ex[-60:]}")
