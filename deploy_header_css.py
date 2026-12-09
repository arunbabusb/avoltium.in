#!/usr/bin/env python3
"""Install AVOLTIUM_HEADER.css as its own Code Snippet (centred logo, LinkedIn button).

Undo: deactivate the snippet "Avoltium Header Layout" in WordPress > Snippets.
Dry run by default; --execute installs or updates it.
"""
import argparse, pathlib, sys
import requests
from deploy_readability_css import CS, H, snippets
import os

NAME = "Avoltium Header Layout"
CSS = pathlib.Path(__file__).with_name("AVOLTIUM_HEADER.css").read_text(encoding="utf-8")
CODE = ("add_action('wp_head', function () {\n    echo <<<'AVCSS'\n<style id=\"av-header-layout\">\n"
        + CSS + "\n</style>\nAVCSS;\n}, 100);\n"
        + "add_action('wp_footer', function () {\n    echo <<<'AVJS'\n<script id=\"av-header-a11y\">\n"
        + "document.querySelectorAll('h1').forEach(function(h){if(!h.textContent.trim()&&!h.querySelector('img[alt]:not([alt=\"\"])')){h.setAttribute('role','presentation');}});\n"
        + "document.querySelectorAll('a[href]').forEach(function(a){if(!a.textContent.trim()&&!a.getAttribute('aria-label')&&!a.querySelector('img[alt]:not([alt=\"\"])')){try{if(new URL(a.href,location.href).pathname==='/'){a.setAttribute('aria-label','Avoltium home');}}catch(e){}}});\n"
        + "</script>\nAVJS;\n}, 100);\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true")
    a = ap.parse_args()
    auth = (os.environ["WP_USERNAME"], os.environ["WP_APP_PASSWORD"])
    existing = next((x for x in snippets(auth) if x.get("name") == NAME), None)
    print(f"{'update' if existing else 'create'} snippet '{NAME}' ({len(CODE)} bytes)")
    if not a.execute:
        print("Dry run: nothing changed.")
        return 0
    body = {"name": NAME, "code": CODE, "scope": "front-end", "active": True,
            "desc": "Centred logo and LinkedIn button in the desktop header (22 Nov 2026)."}
    url = f"{CS}/{existing['id']}" if existing else CS
    r = requests.post(url, json=body, auth=auth, headers=H, timeout=60)
    d = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if not d.get("active") and d.get("id"):
        requests.post(f"{CS}/{d['id']}", json={"active": True}, auth=auth, headers=H, timeout=60)
    print(f"HTTP {r.status_code}; snippet #{d.get('id')} active={d.get('active')}")
    try:
        p = requests.post(f"{os.environ.get('WP_URL', 'https://www.avoltium.in').rstrip('/')}/wp-json/av/v1/purge",
                          auth=auth, timeout=90, headers=H)
        print(f"cache purge: HTTP {p.status_code}")
    except requests.RequestException as e:
        print(f"cache purge failed ({e}); pages refresh as the cache expires")
    return 0 if r.status_code in (200, 201) else 1


if __name__ == "__main__":
    sys.exit(main())
