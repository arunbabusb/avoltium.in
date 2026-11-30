"""Read-only: TechJobs360 category and job-category descriptions that read as India-only."""
import json, re, urllib.request
for tax in ("categories", "job-categories", "job_listing_category"):
    try:
        req = urllib.request.Request(f"https://www.techjobs360.com/wp-json/wp/v2/{tax}?per_page=100&_fields=id,slug,name,count,description", headers={"User-Agent": "Mozilla/5.0 tj-audit"})
        data = json.load(urllib.request.urlopen(req, timeout=60))
    except Exception as e:
        print(tax, "ERR", str(e)[:80]); continue
    print(tax, len(data))
    for t in data:
        d = re.sub(r"<[^>]+>", "", t.get("description") or "").strip()
        if re.search(r"India|Indian|MNC|lakh|LPA|Bangalore|Bengaluru|crore|off-campus|fresher", d, re.I):
            print(f"  {t['id']} {t['slug']} ({t['count']}): {d[:220]}")
