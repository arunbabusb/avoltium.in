"""Visible elements whose text, background or border colour is still blue, in a real browser at laptop width: CHECK_URLS='URL ...'."""
import os, json
from playwright.sync_api import sync_playwright
JS = """() => { const out = []; const blue = (c) => { const m = c.match(/rgba?\\((\\d+), (\\d+), (\\d+)(?:, ([\\d.]+))?\\)/); if (!m) return false;
    const [r, g, b, a] = [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]]; return a > 0.15 && b > 120 && b > r + 45 && b > g + 10; };
  document.querySelectorAll('body *').forEach(e => { const r = e.getBoundingClientRect(); if (r.width < 2 || r.height < 1 || r.bottom < 0 || r.top > 4000) return;
    const c = getComputedStyle(e); if (c.visibility === 'hidden' || c.display === 'none') return;
    const hits = [];
    if (blue(c.backgroundColor)) hits.push('bg ' + c.backgroundColor);
    ['Top', 'Bottom', 'Left', 'Right'].forEach(s => { if (parseFloat(c['border' + s + 'Width']) > 0 && blue(c['border' + s + 'Color'])) hits.push('border' + s + ' ' + c['border' + s + 'Color']); });
    if (e.childNodes.length && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && blue(c.color)) hits.push('text ' + c.color);
    if (hits.length) out.push([e.tagName + '.' + (e.className || '').toString().slice(0, 60), Math.round(r.left), Math.round(r.top), hits.join('; ')]); });
  return out.slice(0, 40); }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for u in os.environ["CHECK_URLS"].split():
        pg = b.new_page(viewport={"width": 1280, "height": 900}); pg.goto(u, wait_until="load", timeout=60000); pg.wait_for_timeout(2500)
        print("====", u)
        for row in pg.evaluate(JS): print("  BLUE", json.dumps(row))
    b.close()
