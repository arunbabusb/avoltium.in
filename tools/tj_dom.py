"""Read-only: print short HTML outlines of chosen parts of live pages (laptop size).
CHECK_URLS="url1 url2" python tools/tj_dom.py
"""
import json
import os

from playwright.sync_api import sync_playwright

URLS = os.environ["CHECK_URLS"].split()
PROBE = r"""() => {
  const out = {};
  const sel = s => { try { return document.querySelector(s); } catch (e) { return null; } };
  const outline = (e, depth) => {
    if (!e || depth < 0) return '';
    const r = e.getBoundingClientRect();
    const cs = getComputedStyle(e);
    let s = '<' + e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).slice(0, 5).join('.') : '') +
      ' y' + Math.round(r.top + scrollY) + ' h' + Math.round(r.height) + ' w' + Math.round(r.width) + ' pt' + cs.paddingTop + ' mt' + cs.marginTop + ' mb' + cs.marginBottom + ' fs' + cs.fontSize + ' c' + cs.color + ' bg' + cs.backgroundColor + '>';
    const kids = [...e.children].slice(0, 8).map(k => outline(k, depth - 1)).filter(Boolean);
    return kids.length ? s + '[' + kids.join(' ') + ']' : s + (e.children.length ? '' : ' "' + e.textContent.trim().slice(0, 40) + '"');
  };
  out.header = outline(sel('header.site-header, #masthead'), 3);
  out.afterHeader = [...document.querySelectorAll('#acc-content > *, .site > *')].slice(0, 8).map(e => outline(e, 1));
  out.content = outline(sel('#content'), 3);
  out.crumbs = outline(sel('.breadcrumb-wrapper, #crumbs, .breadcrumbs, nav.breadcrumb'), 2);
  out.pillar = outline(sel('.tj360-pillar-article'), 2);
  out.topBlock = outline(sel('.entry-content > .single_job_listing, .single_job_listing'), 3);
  out.card = sel('#job-posting-section article.job_listing, div.job_listings article.job_listing') ? sel('#job-posting-section article.job_listing, div.job_listings article.job_listing').outerHTML.slice(0, 2500) : '';
  const nw = sel('.tj-new');
  if (nw) { const a = getComputedStyle(nw, '::after'), b = getComputedStyle(nw, '::before'), p = nw.parentElement;
    out.newPill = { after: a.content + ' ' + a.borderRight + ' ' + a.width, before: b.content + ' ' + b.width, parent: p.tagName + '.' + p.className, parentAfter: getComputedStyle(p, '::after').content, html: p.outerHTML.slice(0, 600) }; }
  out.sidebar = [...document.querySelectorAll('#secondary .widget, aside .widget')].map(w => w.id + ' | ' + w.className.slice(0, 40) + ' | ' + (w.querySelector('.widget-title, h2, h3') || {textContent: ''}).textContent.trim().slice(0, 40) + ' | ' + w.textContent.replace(/\s+/g, ' ').trim().slice(0, 60));
  out.filters = outline(sel('.job_filters'), 3);
  out.blue = [...document.querySelectorAll('main *, #content *')].filter(e => { const c = getComputedStyle(e); const m = (c.color + ' ' + c.borderLeftColor + ' ' + c.backgroundColor).match(/rgb\((\d+), (\d+), (\d+)\)/g) || [];
      return m.some(x => { const [r, g, b] = x.match(/\d+/g).map(Number); return b > 150 && b > r + 60 && b > g + 30; }); })
    .slice(0, 15).map(e => e.tagName + '.' + String(e.className).slice(0, 40) + ' ' + getComputedStyle(e).color + ' bl:' + getComputedStyle(e).borderLeftColor + ' "' + e.textContent.trim().slice(0, 25) + '"');
  out.fonts = ['h1', 'h2', '.job_description h2', '.job_description h3', '#job-posting-section h2.entry-title', 'body'].map(s => { const e = sel(s); return e ? s + ': ' + getComputedStyle(e).fontFamily.slice(0, 60) + ' ws=' + getComputedStyle(e).wordSpacing + ' ls=' + getComputedStyle(e).letterSpacing : null; }).filter(Boolean);
  return out;
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for u in URLS:
        c = b.new_context(viewport={"width": 1366, "height": 900})
        pg = c.new_page()
        try:
            pg.goto(u, wait_until="load", timeout=90000)
            pg.wait_for_timeout(4000)
            print("=" * 80, "\n", u)
            print(json.dumps(pg.evaluate(PROBE), indent=1))
        except Exception as e:
            print("ERR", u, str(e)[:200])
        c.close()
    b.close()
