"""Print a page's rendered HTML (tags kept, long URLs shortened). CHECK_URLS = "slug"."""
import os, re, json, urllib.request
slug = os.environ["CHECK_URLS"].split()[0]
u = f"https://avoltium.in/wp-json/wp/v2/pages?slug={slug}&_fields=id,title,content"
for p in json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()):
    h = p["content"]["rendered"]
    print("====", p["id"], p["title"]["rendered"], len(h))
    print(re.sub(r"<style.*?</style>", "<style>…</style>", re.sub(r"<script.*?</script>", "<script>…</script>", h, flags=re.S), flags=re.S)[:6000])
