"""Read-only: small JPEG screenshots printed into the log (base64), plus the CSS
rules that set a width limit on the page box. Usage:
CHECK_URLS="url1 url2" SIZES="412x915m 768x1024m 1366x768" python tools/tj_shots.py
A trailing "m" = phone/tablet (touch, mobile user agent). Optional ZOOM=0.67.
"""
import base64
import json
import os

from playwright.sync_api import sync_playwright

URLS = os.environ["CHECK_URLS"].split()
SIZES = os.environ.get("SIZES", "412x915m 1366x768 1920x1080").split()
CLIP_H = int(os.environ.get("CLIP_H", "2200"))

RULES = r"""() => {
  const want = ['#page', '.site', 'body', 'html', '#acc-content', '.tj360-ad-slot', '.tj360-home-ad'];
  const out = [];
  for (const sh of document.styleSheets) {
    let rules; try { rules = sh.cssRules; } catch (e) { continue; }
    const walk = (list, media) => { for (const r of list) {
      if (r.cssRules && r.media) { walk(r.cssRules, r.media.mediaText); continue; }
      if (!r.selectorText || !r.style) continue;
      const hit = want.some(w => r.selectorText.split(',').some(s => s.trim() === w || s.trim().endsWith(' ' + w) || s.trim().endsWith(w)));
      if (hit && (r.style.maxWidth || r.style.width || r.style.margin || r.style.background || r.style.backgroundColor))
        out.push((sh.href || (sh.ownerNode && sh.ownerNode.id) || 'inline').split('/').pop().slice(0, 50) + ' @' + (media || '') + ' ' + r.selectorText.slice(0, 80) + ' {' + r.style.cssText.slice(0, 160) + '}');
    } };
    walk(rules, '');
  }
  return out;
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for i, u in enumerate(URLS):
        for s in SIZES:
            mobile = s.endswith("m")
            w, h = (int(x) for x in s.rstrip("m").split("x"))
            ctx = {"viewport": {"width": w, "height": h}, "device_scale_factor": 1}
            if mobile:
                ctx.update(is_mobile=True, has_touch=True, user_agent=p.devices["Pixel 7"]["user_agent"])
            c = b.new_context(**ctx)
            pg = c.new_page()
            try:
                pg.goto(u, wait_until="load", timeout=90000)
                pg.wait_for_timeout(5000)
                if os.environ.get("ZOOM"):
                    pg.evaluate(f"document.body.style.zoom='{os.environ['ZOOM']}'")
                if i == 0 and s == SIZES[0]:
                    print("RULES", json.dumps(pg.evaluate(RULES), indent=0))
                height = min(CLIP_H, pg.evaluate("document.documentElement.scrollHeight"))
                pg.set_viewport_size({"width": w, "height": height})
                pg.wait_for_timeout(1500)
                img = pg.screenshot(type="jpeg", quality=40)
                enc = base64.b64encode(img).decode()
                print(f"SHOT {i} {s} {u} {len(img)}", flush=True)
                for k in range(0, len(enc), 3000):
                    print(f"B64 {i} {s} {k // 3000:04d} {enc[k:k + 3000]}", flush=True)
            except Exception as e:
                print("ERR", s, u, str(e)[:200])
            c.close()
    b.close()
