"""Read-only: pages, emails anywhere on the site, widgets, snippets, settings."""
import base64, html, json, os, re, urllib.request

WP = (os.getenv("WP_URL") or os.getenv("TECHJOBS_WP_URL")).rstrip("/")
U = os.getenv("WP_USERNAME") or os.getenv("TECHJOBS_WP_USERNAME")
P = os.getenv("WP_APP_PASSWORD") or os.getenv("TECHJOBS_WP_APP_PASSWORD")
AUTH = "Basic " + base64.b64encode(f"{U}:{P}".encode()).decode()
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

def get(path, raw=False):
    req = urllib.request.Request(WP + path, headers={"Authorization": AUTH, "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        body = r.read().decode("utf-8", "replace")
        return (body, dict(r.headers)) if raw else json.loads(body)

def all_of(route, fields):
    out, page = [], 1
    while True:
        try:
            rows = get(f"/wp-json/wp/v2/{route}?per_page=100&page={page}&context=edit&_fields={fields}")
        except Exception as e:
            print(f"  ({route} page {page}: {e})"); break
        out += rows
        if len(rows) < 100: break
        page += 1
    return out

print("SITE", WP)
s = get("/wp-json/wp/v2/settings")
print("SETTINGS title=%r tagline=%r admin_email=%r" % (s.get("title"), s.get("description"), s.get("email")))
print("\nPAGES:")
for p in all_of("pages", "id,slug,status,title,content,modified,template"):
    raw = p["content"]["raw"]
    em = sorted(set(EMAIL.findall(raw)))
    print(f"  {p['id']:>6} {p['status'][:4]} /{p['slug']}/ {html.unescape(p['title']['raw'])[:50]!r} len={len(raw)} mod={p['modified'][:10]} emails={em}")
try:
    w = get("/wp-json/wp/v2/widgets?_fields=id,sidebar,rendered")
    print("\nWIDGETS with emails:", [(x["id"], x["sidebar"], sorted(set(EMAIL.findall(x.get("rendered") or "")))) for x in w if EMAIL.search(x.get("rendered") or "")])
except Exception as e:
    print("\nwidgets:", e)
try:
    sn = get("/wp-json/code-snippets/v1/snippets")
    print("SNIPPETS with emails:", [(x["id"], x["name"], x.get("active"), sorted(set(EMAIL.findall(x.get("code") or "")))) for x in sn if EMAIL.search(x.get("code") or "")])
except Exception as e:
    print("snippets:", e)
home, _ = get("/", raw=True)
print("HOME PAGE emails:", sorted(set(EMAIL.findall(home)) - {"x@x.x"}))
for slug in ("privacy-policy", "contact", "contact-us", "about", "about-us"):
    try:
        b, _ = get(f"/{slug}/", raw=True)
        print(f"/{slug}/ emails:", sorted(set(EMAIL.findall(b))))
    except Exception as e:
        print(f"/{slug}/:", getattr(e, "code", e))
try:
    _, h = get("/wp-json/wp/v2/posts?per_page=1&_fields=id", raw=True)
    print("POSTS total:", h.get("X-WP-Total") or h.get("x-wp-total"))
except Exception as e:
    print("posts total:", e)
