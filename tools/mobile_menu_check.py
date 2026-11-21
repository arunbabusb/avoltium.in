"""Open the home page as a phone, open the menu, and report why taps fail."""
import json, os, sys
from playwright.sync_api import sync_playwright

URL = os.environ.get("CHECK_URL", "https://www.avoltium.in/")
OPENERS = ["#td-top-mobile-toggle", ".tdb-mobile-menu-button", ".td-mobile-nav-button",
           "a.tdb-mobile-menu-button", ".td-header-mobile-wrap .tdb-mobile-menu-button i"]

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(**p.devices["Pixel 7"])
    page = ctx.new_page()
    errors = []
    page.on("console", lambda m: m.type == "error" and errors.append(m.text[:200]))
    page.on("pageerror", lambda e: errors.append("PAGEERROR " + str(e)[:200]))
    page.goto(URL, wait_until="load", timeout=90000)
    page.wait_for_timeout(4000)
    info = page.evaluate("""() => ({
      delayedJs: document.querySelectorAll('script[type="litespeed/javascript"]').length,
      ucss: !!document.querySelector('link[href*="/litespeed/ucss/"], style#litespeed-ucss, link[data-optimized][href*="ucss"]'),
      cssLinks: [...document.querySelectorAll('link[rel=stylesheet]')].map(l=>l.href.split('/').slice(-2).join('/')).slice(0,12),
      mobileNav: !!document.querySelector('#td-mobile-nav'),
    })""")
    print("PAGE", json.dumps(info))
    opened = None
    for sel in OPENERS:
        el = page.query_selector(sel)
        if el and el.is_visible():
            el.click(); opened = sel; break
    page.wait_for_timeout(1500)
    page.screenshot(path="menu_open.png")
    print("OPENED WITH", opened)
    links = page.evaluate("""() => [...document.querySelectorAll('#td-mobile-nav .td-mobile-content a, #td-mobile-nav a')].slice(0,40).map(a => {
      const r = a.getBoundingClientRect(); const cx = r.x + r.width/2, cy = r.y + r.height/2;
      const top = document.elementFromPoint(Math.max(1,Math.min(cx, innerWidth-1)), Math.max(1,Math.min(cy, innerHeight-1)));
      const cs = getComputedStyle(a);
      return {text: a.textContent.trim().slice(0,40), href: a.getAttribute('href'), w: Math.round(r.width), h: Math.round(r.height), y: Math.round(r.y),
              vis: cs.visibility, pe: cs.pointerEvents, op: cs.opacity,
              onTop: top ? (top === a || a.contains(top) || top.contains(a) ? 'self' : (top.tagName + '#' + top.id + '.' + String(top.className).slice(0,60))) : null};
    })""")
    for l in links:
        if l["text"]:
            print("LINK", json.dumps(l))
    nav = page.evaluate("""() => { const n = document.querySelector('#td-mobile-nav'); if (!n) return null; const cs = getComputedStyle(n);
      const bg = document.querySelector('.td-menu-background'); const bcs = bg && getComputedStyle(bg);
      return {z: cs.zIndex, pos: cs.position, vis: cs.visibility, op: cs.opacity, pe: cs.pointerEvents, tr: cs.transform, bodyClass: document.body.className.slice(0,300),
              bgZ: bcs && bcs.zIndex, bgPe: bcs && bcs.pointerEvents, bgOp: bcs && bcs.opacity}; }""")
    print("NAV", json.dumps(nav))
    # Tap the first real link the way a finger would, at its centre.
    target = next((l for l in links if l["text"] and l["href"] and l["href"] not in ("#", "") and l["h"] > 0), None)
    if target:
        el = page.locator("#td-mobile-nav a", has_text=target["text"]).first
        bb = el.bounding_box()
        before = page.url
        try:
            with page.expect_navigation(timeout=15000):
                page.mouse.click(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
            print("TAP", target["text"], "->", page.url)
        except Exception as e:
            print("TAP", target["text"], "-> no navigation", str(e)[:120], "url still", page.url == before)
        page.screenshot(path="after_tap.png")
    print("ERRORS", json.dumps(errors[:15]))
    import time
    seen = []
    for l in links:
        h = l["href"]
        if h and h.startswith("http") and h not in seen:
            seen.append(h)
    for h in seen:
        t0 = time.time()
        try:
            r = page.goto(h, wait_until="domcontentloaded", timeout=45000)
            st = r.status if r else "?"
            cache = (r.headers.get("x-litespeed-cache") or r.headers.get("x-qc-cache") or "-") if r else "-"
        except Exception as e:
            st, cache = "TIMEOUT/" + type(e).__name__, "-"
        print("LOAD", st, f"{time.time()-t0:.1f}s", cache, h.replace("https://www.avoltium.in", ""))
    b.close()
