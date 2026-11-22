#!/usr/bin/env python3
"""Install the "Paid AI work for engineers" box under Avoltium's AI articles.

TechJobs360's strength is its jobs, and its Worldwide Remote Jobs page lists
the AI-training platforms that hire engineers (Mercor, Alignerr, micro1 ...).
Avoltium's AI for Engineering readers are exactly those engineers, so each AI
article ends with one short box pointing there (Arun, 22 Nov 2026: bring each
site's strengths to the other). Plain link, no referral code on Avoltium; the
box says the TechJobs360 page carries labelled referral links.

Undo: deactivate the snippet "Avoltium Sister-site Box" in WordPress > Snippets.
Dry run by default; --execute installs or updates it.
"""
import argparse, os, sys
import requests
from deploy_readability_css import CS, H, snippets

NAME = "Avoltium Sister-site Box"
URL = "https://www.techjobs360.com/job-category/worldwide-remote-jobs/"
CODE = r"""add_filter('the_content', function ($c) {
    if (!is_singular('post') || !in_the_loop() || !is_main_query()) { return $c; }
    if (!has_category(array(90, 'ai-for-engineering', 'ai-news', 'ai-courses'))) { return $c; }
    $url = '__URL__';
    $box = '<aside class="av-sister" id="av-sister" style="margin:28px 0 8px;padding:16px 18px;border:1px solid #cfe3d8;'
         . 'border-left:4px solid #1f6f4a;border-radius:10px;background:#f4faf6;font-size:16px;line-height:1.55">'
         . '<p style="margin:0 0 6px"><strong>Paid AI work for engineers</strong></p>'
         . '<p style="margin:0 0 8px">AI labs pay engineers to write and review expert tasks for their models, often remote and part-time. '
         . 'Our sister site TechJobs360 lists current roles from Mercor, Alignerr and other platforms in one place.</p>'
         . '<p style="margin:0"><a href="' . esc_url($url) . '" target="_blank" rel="noopener">See remote AI jobs on TechJobs360 &rarr;</a> '
         . '<span style="color:#555;font-size:14px">(some links on that page are labelled referral links)</span></p></aside>';
    return $c . $box;
}, 20);
""".replace("__URL__", URL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args()
    auth = (os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"])
    existing = next((x for x in snippets(auth) if x.get("name") == NAME), None)
    print(f"{'update' if existing else 'create'} snippet '{NAME}' ({len(CODE)} bytes)")
    if not a.execute:
        print(CODE)
        print("Dry run: nothing changed.")
        return 0
    body = {"name": NAME, "code": CODE, "scope": "front-end", "active": True,
            "desc": "Box under AI articles pointing to TechJobs360 remote AI jobs (22 Nov 2026)."}
    url = f"{CS}/{existing['id']}" if existing else CS
    r = requests.post(url, json=body, auth=auth, headers=H, timeout=60)
    d = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if not d.get("active") and d.get("id"):
        requests.post(f"{CS}/{d['id']}", json={"active": True}, auth=auth, headers=H, timeout=60)
    print(f"HTTP {r.status_code}; snippet #{d.get('id')} active={d.get('active')} {str(d.get('code_error') or '')[:200]}")
    try:
        p = requests.post(f"{os.environ.get('WP_URL', 'https://www.avoltium.in').rstrip('/')}/wp-json/av/v1/purge",
                          auth=auth, timeout=90, headers=H)
        print(f"cache purge: HTTP {p.status_code}")
    except requests.RequestException as e:
        print(f"cache purge failed ({e})")
    return 0 if r.status_code in (200, 201) else 1


if __name__ == "__main__":
    sys.exit(main())
