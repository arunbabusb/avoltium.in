"""Read-only AdSense readiness audit for avoltium.in.

Checks what Google's reviewers look at: ads.txt, the policy pages and links to
them, a consent message for EEA/UK visitors, thin or theme-demo pages, short
posts, posts without a picture, duplicate titles, empty categories, and whether
articles carry the AI/editorial disclosure. Prints a report; changes nothing.
"""
import base64, html, json, os, re, urllib.request
from collections import Counter

WP = os.environ["WP_URL"].rstrip("/")
AUTH = "Basic " + base64.b64encode(f"{os.environ['WP_USERNAME']}:{os.environ['WP_APP_PASSWORD']}".encode()).decode()
UA = {"User-Agent": "Mozilla/5.0 (AdSense readiness audit)"}


def fetch(url, auth=False):
    h = dict(UA)
    if auth:
        h["Authorization"] = AUTH
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, r.read().decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, "", {}
    except Exception as e:
        return 0, str(e), {}


def api(path):
    code, body, hdr = fetch(WP + "/wp-json/" + path, auth=True)
    return (json.loads(body) if code == 200 else []), hdr


def all_rows(route, fields, extra=""):
    out, page = [], 1
    while True:
        rows, _ = api(f"wp/v2/{route}?per_page=100&page={page}&context=edit&_fields={fields}{extra}")
        out += rows or []
        if not rows or len(rows) < 100:
            return out
        page += 1


def words(raw):
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw or "", flags=re.S | re.I)
    text = re.sub(r"<[^>]+>|\[/?[a-z_]+[^\]]*\]", " ", text)
    return len(re.findall(r"[A-Za-z0-9][\w'-]*", html.unescape(text)))


issues = []
def flag(level, msg):
    issues.append((level, msg))
    print(f"  [{level}] {msg}")


print("SITE", WP)
print("\n1. ads.txt")
code, body, _ = fetch(WP + "/ads.txt")
pubs = re.findall(r"pub-\d{10,}", body)
print(f"  HTTP {code}; lines={len([l for l in body.splitlines() if l.strip()])}; publisher ids={sorted(set(pubs))}")
if code != 200 or not pubs:
    flag("FIX", "ads.txt missing or has no google.com publisher line")

print("\n2. Home page: ads code, consent, policy links")
code, home, hdr = fetch(WP + "/")
print(f"  HTTP {code}; bytes={len(home)}")
print("  adsbygoogle script:", "pagead2.googlesyndication.com" in home, "| client ids:", sorted(set(re.findall(r"ca-pub-\d+", home))))
cmp = any(k in home for k in ("fundingchoicesmessages", "googlefc", "cookieyes", "complianz", "cookie-law-info", "iubenda", "cmplz", "cookiebot"))
print("  consent message (CMP) found:", cmp)
if not cmp:
    flag("FIX", "no consent message for EEA/UK visitors; Google asks for a certified CMP (AdSense > Privacy & messaging is free)")
links = {k: bool(re.search(k, home, re.I)) for k in (r"/privacy", r"/terms|/terms-of-use|/terms-and-conditions", r"/disclaimer", r"/contact", r"/about", r"/cookie")}
print("  footer/nav links:", links)
for k, ok in links.items():
    if not ok and k not in (r"/cookie",):
        flag("FIX", f"home page has no link matching {k}")
print("  noindex on home:", bool(re.search(r'<meta[^>]+robots[^>]+noindex', home, re.I)))

print("\n3. Pages")
pages = all_rows("pages", "id,slug,status,title,content,link,modified")
demo_re = re.compile(r"^(tds-|td-|sample-page|elementor|checkout|cart|my-account|shop|login|register|demo)", re.I)
for p in sorted(pages, key=lambda x: x["slug"]):
    raw = p["content"]["raw"]
    n = words(raw)
    title = html.unescape(p["title"]["raw"])
    tag = ""
    if p["status"] == "publish" and demo_re.search(p["slug"]):
        tag = "DEMO"
    elif p["status"] == "publish" and n < 150 and "[" not in raw and "tdc_zone" not in raw:
        tag = "THIN"
    print(f"  {p['id']:>6} {p['status'][:4]} /{p['slug']}/ {title[:40]!r} words={n} {tag}")
    if tag == "DEMO":
        flag("FIX", f"theme demo page is public: /{p['slug']}/ (id {p['id']}) - set to draft or noindex")
    elif tag == "THIN":
        flag("WARN", f"thin public page /{p['slug']}/ ({n} words)")
need = {"privacy": r"privacy", "terms": r"terms", "disclaimer": r"disclaimer", "contact": r"contact", "about": r"about"}
for k, rx in need.items():
    if not any(re.search(rx, p["slug"]) and p["status"] == "publish" for p in pages):
        flag("FIX", f"no published {k} page")

print("\n4. Posts")
posts = all_rows("posts", "id,slug,status,title,content,featured_media,categories,date", "&status=publish")
print(f"  published posts: {len(posts)}")
wc = {p["id"]: words(p["content"]["raw"]) for p in posts}
short = [p for p in posts if wc[p["id"]] < 600]
nopic = [p for p in posts if not p.get("featured_media")]
disc = [p for p in posts if not re.search(r"av-provenance|How this article was made|editorial note|AI-assisted|generated with", p["content"]["raw"], re.I)]
dups = [t for t, c in Counter(html.unescape(p["title"]["raw"]).strip().lower() for p in posts).items() if c > 1]
print(f"  median words: {sorted(wc.values())[len(wc)//2] if wc else 0}; under 600 words: {len(short)}; no featured image: {len(nopic)}; no editorial/AI note: {len(disc)}; duplicate titles: {len(dups)}")
for p in short[:25]:
    print(f"    short: {p['id']} {wc[p['id']]}w {html.unescape(p['title']['raw'])[:70]!r} {p['date'][:10]}")
for p in disc[:25]:
    print(f"    no note: {p['id']} {html.unescape(p['title']['raw'])[:70]!r}")
for t in dups:
    print(f"    duplicate title: {t[:80]!r}")
if short:
    flag("WARN", f"{len(short)} posts under 600 words (Google calls this low-value content if many)")
if nopic:
    flag("WARN", f"{len(nopic)} posts with no featured image")
if disc:
    flag("WARN", f"{len(disc)} posts without the editorial/AI note")
if dups:
    flag("FIX", f"{len(dups)} duplicate post titles")

print("\n5. Categories")
cats = all_rows("categories", "id,name,slug,count,parent")
for c in sorted(cats, key=lambda c: (c["parent"], c["name"])):
    print(f"  {c['id']:>5} parent={c['parent']:<4} {c['count']:>4}  {c['name']}")
empty = [c for c in cats if c["count"] == 0]
if empty:
    flag("WARN", f"{len(empty)} empty categories: {', '.join(c['name'] for c in empty)[:300]}")

print("\n6. Sample article page")
if posts:
    latest = max(posts, key=lambda p: p["date"])
    code, body, _ = fetch(WP + f"/?p={latest['id']}")
    print(f"  {latest['slug']} HTTP {code}; ad units: {body.count('adsbygoogle')}; has author/byline: {bool(re.search(r'author', body, re.I))}; has date: {bool(re.search(r'datetime=', body))}")

print("\nSUMMARY")
for lvl in ("FIX", "WARN"):
    for l, m in issues:
        if l == lvl:
            print(f"  {l}: {m}")
print(f"  total FIX={sum(1 for l, _ in issues if l == 'FIX')} WARN={sum(1 for l, _ in issues if l == 'WARN')}")
