"""Print the header structure around the logo and the LinkedIn link (desktop and phone)."""
import json, os
from playwright.sync_api import sync_playwright
U = os.environ.get("CHECK_URLS", "https://www.avoltium.in/").split()[0]
JS = """() => {
  const chain = (el) => { const out = []; for (let e = el, i = 0; e && i < 16; e = e.parentElement, i++) {
      const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
      out.push(`${e.tagName}#${e.id}.${String(e.className).replace(/\\s+/g,'.').slice(0,90)} [x${Math.round(r.x)} w${Math.round(r.width)} y${Math.round(r.y)} h${Math.round(r.height)} ${cs.display} jc:${cs.justifyContent} ta:${cs.textAlign}]`); } return out; };
  const logo = [...document.querySelectorAll('header img, .td-header-template-wrap img, .tdc-header-wrap img, img')].find(i => /logo|avoltium/i.test(i.alt + i.src) && i.getBoundingClientRect().width > 20);
  const li = [...document.querySelectorAll('a')].find(a => /linkedin/i.test(a.href) && a.getBoundingClientRect().width > 0);
  const title = [...document.querySelectorAll('a, span, div, h1, p')].find(e => e.children.length === 0 && /^Avoltium$/.test(e.textContent.trim()) && e.getBoundingClientRect().y < 300);
  const sels = ['.tdc-header-wrap', '.td-header-template-wrap', '.tdc_zone', '.vc_row:has(.tdb_header_logo)', '.tdc-header-wrap .vc_row:has(.tdb_header_logo)', '.tdc-header-wrap .tdm_block_socials', '.tdm_block_socials', 'header', '#td-header-menu'];
  const counts = Object.fromEntries(sels.map(s => { try { return [s, document.querySelectorAll(s).length]; } catch (e) { return [s, 'ERR']; } }));
  const st = document.getElementById('av-header-layout');
  const bgOf = (el) => { for (let e = el; e; e = e.parentElement) { const cs = getComputedStyle(e); if (cs.backgroundImage !== 'none' || !/rgba\(0, 0, 0, 0\)|transparent/.test(cs.backgroundColor)) return `${e.tagName}.${String(e.className).slice(0,40)} ${cs.backgroundColor} ${cs.backgroundImage.slice(0,60)}`; } return 'none'; };
  const pill = document.querySelector('.td-header-desktop-wrap .tdm_block_socials .tdm-social-item');
  const pr = pill && pill.getBoundingClientRect();
  const lg = document.querySelector('.td-header-desktop-wrap .tdb_header_logo .tdb-logo-a'); const lr = lg && lg.getBoundingClientRect();
  const summary = {logoCentre: lr && Math.round(lr.x + lr.width / 2), logoBox: lr && [Math.round(lr.x), Math.round(lr.y), Math.round(lr.width), Math.round(lr.height)], pillBox: pr && [Math.round(pr.x), Math.round(pr.y), Math.round(pr.width), Math.round(pr.height)], pillText: pill && pill.innerText.trim(), behindPill: pill && bgOf(pill.parentElement), topBarH: (() => { const r = document.querySelector('.td-header-desktop-wrap .vc_row:has(.tdm_block_socials)'); return r && Math.round(r.getBoundingClientRect().height); })()};
  return {summary, counts, cssLen: st && st.textContent.length, cssHead: st && st.textContent.slice(0,160), css: !!document.getElementById('av-header-layout'), readab: !!document.getElementById('av-readability'), vw: innerWidth, logo: logo && {src: logo.src.split('/').pop(), chain: chain(logo)}, linkedin: li && {html: li.outerHTML.slice(0,200), chain: chain(li)}, title: title && chain(title).slice(0,4)};
}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, ctx in (("desk", {"viewport": {"width": 1440, "height": 900}}), ("mob", p.devices["Pixel 7"])):
        c = b.new_context(**ctx); pg = c.new_page(); pg.goto(U + ("&" if "?" in U else "?") + "nocache=" + str(__import__("time").time()), wait_until="load", timeout=90000); pg.wait_for_timeout(3000)
        print(name, json.dumps(pg.evaluate(JS), indent=1)[:6000])
        c.close()
    b.close()
