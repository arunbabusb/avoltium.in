"""Print the plain text of posts matching a search, around a marker. CHECK_URLS = "search marker"."""
import os, re, html, urllib.request, urllib.parse, json
parts = os.environ["CHECK_URLS"].split(); Q = parts[0]; MARK = parts[1] if len(parts) > 1 else ""
u = "https://avoltium.in/wp-json/wp/v2/posts?" + urllib.parse.urlencode({"search": Q, "per_page": 5, "_fields": "title,link,content"})
for p in json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()):
    t = html.unescape(re.sub(r"<[^>]+>", " ", p["content"]["rendered"])); t = re.sub(r"\s+", " ", t)
    print("====", html.unescape(p["title"]["rendered"]), p["link"])
    i = t.find(MARK) if MARK else 0
    A = int(parts[2]) if len(parts) > 2 else 600
    print(t[max(0, i - 200): i + A] if i >= 0 else "(marker not found)")
