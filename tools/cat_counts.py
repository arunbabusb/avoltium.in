"""Posts per category (public REST), with parent."""
import json, urllib.request
u = "https://avoltium.in/wp-json/wp/v2/categories?per_page=100&_fields=id,name,slug,count,parent"
cats = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
by = {c["id"]: c for c in cats}
for c in sorted(cats, key=lambda c: (by.get(c["parent"], c)["name"], c["parent"] != 0, c["name"])):
    kids = sum(k["count"] for k in cats if k["parent"] == c["id"])
    print(f"CAT {c['id']:>4} {('  ' if c['parent'] else '') + c['name']:<34} own {c['count']:>3}  +children {kids:>3}  /category/{c['slug']}/")
t = json.loads(urllib.request.urlopen(urllib.request.Request("https://avoltium.in/wp-json/wp/v2/tags?per_page=5&orderby=count&order=desc&_fields=name,slug,count", headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
for x in t: print(f"TAG {x['count']:>3} {x['name']:<30} /tag/{x['slug']}/")
