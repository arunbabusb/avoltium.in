"""Read-only layout audit for a few live pages (phone + laptop widths).

For each URL and screen size it reports: page width vs screen width, where the
main content box sits (left/right gap), what makes the side gaps, every ad slot
(size, position, filled or empty), text sizes on job cards and the job page,
logo sizes, and anything wider than the screen. Saves screenshots.
Usage: CHECK_URLS="url1 url2" python tools/tj_layout_audit.py
"""
import json
import os

from playwright.sync_api import sync_playwright

URLS = os.environ["CHECK_URLS"].split()
SIZES = [
    ("mob", None),
    ("lap1366", {"width": 1366, "height": 768}),
    ("lap1536", {"width": 1536, "height": 864}),
    ("desk1920", {"width": 1920, "height": 1080}),
]

PROBE = r"""() => {
  const R = e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top + scrollY), Math.round(r.width), Math.round(r.height)]; };
  const cs = (e, p) => e ? getComputedStyle(e)[p] : null;
  const pick = sel => document.querySelector(sel);
  const out = { iw: innerWidth, sw: document.documentElement.scrollWidth, sh: document.documentElement.scrollHeight,
                bodyBg: cs(document.body, 'backgroundColor'), bodyClass: document.body.className.slice(0, 300) };
  // main wrappers, outermost first
  out.wrappers = ['#page', '.site', '#acc-content', '#content', '.site-content', '#content > .container', '.site-main', 'main', '#primary',
                  '#banner-section', '#job-posting-section', '#job-posting-section .container', '.site-header', '.site-footer', 'header .container']
    .map(s => { const e = pick(s); return e ? s + ' ' + JSON.stringify(R(e)) + ' mw=' + cs(e,'maxWidth') + ' ml=' + cs(e,'marginLeft') + ' bg=' + cs(e,'backgroundColor') + ' pad=' + cs(e,'paddingLeft') : null; })
    .filter(Boolean);
  // widest visible blocks whose right edge stops well short of the screen (cause of empty side area)
  const big = [...document.querySelectorAll('body > *, body > * > *, body > * > * > *')].filter(e => { const r = e.getBoundingClientRect(); return r.height > 200 && r.width > 300; });
  out.blocks = big.slice(0, 25).map(e => e.tagName + '#' + e.id + '.' + String(e.className).slice(0, 60) + ' ' + JSON.stringify(R(e)) + ' mw=' + cs(e,'maxWidth'));
  // ads
  const ads = [...document.querySelectorAll('ins.adsbygoogle, .google-auto-placed, [id^="aswift"], iframe[src*="googlesyndication"], iframe[id^="google_ads"], [class*="ad-slot"], [class*="tj360-ad"], .adsbygoogle-noablate, [id*="google_vignette"], [class*="anchor"]')];
  out.ads = ads.slice(0, 40).map(e => {
    const r = R(e);
    return e.tagName + '#' + (e.id||'').slice(0,30) + '.' + String(e.className).slice(0, 60) + ' ' + JSON.stringify(r) +
      ' status=' + (e.getAttribute('data-ad-status') || '') + ' fmt=' + (e.getAttribute('data-ad-format') || '') +
      ' pos=' + cs(e,'position') + ' parent=' + ((e.parentElement && (e.parentElement.id || String(e.parentElement.className).slice(0,50))) || '');
  });
  // job cards (home + lists)
  const card = pick('#job-posting-section article.job_listing, .job_listings article.job_listing, ul.job_listings li.job_listing, article.job_listing, .tj360c-card');
  if (card) {
    const t = card.querySelector('h2, h3, .entry-title, .position h3');
    const co = card.querySelector('.company-name, .company, .company strong');
    const meta = card.querySelector('.entry-meta, .meta, .location');
    const tag = card.querySelector('.job-type, li.job-type');
    const img = card.querySelector('img');
    out.card = { box: R(card), title: t && [cs(t,'fontSize'), cs(t,'fontWeight'), t.textContent.trim().slice(0, 60)],
      company: co && [cs(co,'fontSize'), co.textContent.trim().slice(0, 30)], meta: meta && [cs(meta,'fontSize'), meta.textContent.replace(/\s+/g,' ').trim().slice(0, 80)],
      tag: tag && cs(tag,'fontSize'), logo: img && [Math.round(img.getBoundingClientRect().width), Math.round(img.getBoundingClientRect().height), img.naturalWidth, (img.currentSrc||img.src).split('/').pop().slice(0, 50)] };
    const all = [...document.querySelectorAll('#job-posting-section article.job_listing, .job_listings article.job_listing, ul.job_listings li.job_listing')];
    out.cardCount = all.length;
    out.cardCols = [...new Set(all.map(c => Math.round(c.getBoundingClientRect().left)))].length;
    out.cardLogos = all.slice(0, 12).map(c => { const i = c.querySelector('img'); return i ? (i.naturalWidth + 'px ' + (i.currentSrc||i.src).split('/').pop().slice(0, 40)) : 'none'; });
  }
  // job page
  const h1 = pick('h1');
  out.h1 = h1 && [cs(h1,'fontSize'), h1.textContent.trim().slice(0, 80), R(h1)];
  const art = pick('body.tj360-newlook .site-main>article, .single_job_listing');
  if (art) out.jobBox = R(art);
  const small = [...document.querySelectorAll('main *, #content *')].filter(e => e.children.length === 0 && e.offsetParent && e.textContent.trim().length > 2 && parseFloat(getComputedStyle(e).fontSize) < 13);
  out.smallText = small.slice(0, 25).map(e => getComputedStyle(e).fontSize + ' ' + e.tagName + '.' + String(e.className).slice(0, 40) + ': ' + e.textContent.trim().slice(0, 40));
  out.smallTextCount = small.length;
  // overflow
  out.wide = [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.right > innerWidth + 1 && getComputedStyle(e).position !== 'fixed'; })
    .filter(e => ![...e.children].some(c => c.getBoundingClientRect().right > innerWidth + 1))
    .slice(0, 8).map(e => e.tagName + '#' + e.id + '.' + String(e.className).slice(0, 50) + ' ' + JSON.stringify(R(e)));
  out.fixed = [...document.querySelectorAll('body *')].filter(e => getComputedStyle(e).position === 'fixed' && e.offsetWidth > 0 && e.offsetHeight > 0)
    .slice(0, 12).map(e => e.tagName + '#' + (e.id||'').slice(0,30) + '.' + String(e.className).slice(0, 50) + ' ' + JSON.stringify(R(e)));
  return out;
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    # "auto-job" / "auto-post" = first job / first article linked from the first URL
    if any(u.startswith("auto-") for u in URLS):
        c = b.new_context(viewport={"width": 1366, "height": 768})
        pg = c.new_page()
        pg.goto(URLS[0], wait_until="load", timeout=90000)
        links = pg.evaluate("""() => ({
          job: (document.querySelector('#job-posting-section h2 a, article.job_listing h2 a, .job_listings a[href*="/job"]') || {}).href || '',
          post: (document.querySelector('#blog-section h3 a, #blog-section h2 a, .tj-home-articles a, article.post h3 a') || {}).href || '' })""")
        c.close()
        URLS = [links.get(u[5:], "") if u.startswith("auto-") else u for u in URLS]
        URLS = [u for u in URLS if u]
        print("resolved:", URLS)
    for i, u in enumerate(URLS):
        for name, vp in SIZES:
            ctx = p.devices["Pixel 7"] if vp is None else {"viewport": vp}
            c = b.new_context(**ctx)
            pg = c.new_page()
            try:
                r = pg.goto(u, wait_until="load", timeout=90000)
                pg.wait_for_timeout(6000)
                info = pg.evaluate(PROBE)
                print("=" * 100)
                print(name, r.status if r else "?", u)
                print(json.dumps(info, indent=1))
                if name in ("mob", "lap1366", "desk1920"):
                    pg.screenshot(path=f"tj_{i}_{name}_top.png")
                    pg.screenshot(path=f"tj_{i}_{name}_full.png", full_page=True)
            except Exception as e:  # keep going on one bad page
                print(name, "ERR", u, str(e)[:200])
            c.close()
    b.close()
