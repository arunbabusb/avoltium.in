"""Job page: what alert/Telegram bits exist, Webpushr presence, end-of-page order."""
import json, os
from playwright.sync_api import sync_playwright
JS = """() => { const q = s => [...document.querySelectorAll(s)];
  return {webpushr: typeof window.webpushr, tg: q('a[href*="t.me/"]').map(a => a.className + '|' + a.textContent.trim().slice(0,40) + '|' + (a.getBoundingClientRect().height>0)),
   endOrder: q('.single-job .entry-content > *, .single_job_listing > *').slice(-10).map(e => e.tagName + '.' + (e.className||'').toString().slice(0,40)),
   like: (()=>{const e=document.querySelector('.tj-like'); return e? {h:e.getBoundingClientRect().height, txt:e.textContent.trim().replace(/\s+/g,' '), oldCard: (document.querySelector('.tj360-alert-card')||{getBoundingClientRect:()=>({height:0})}).getBoundingClientRect().height}:null})(), card: (()=>{const e=document.querySelector('.tj360-alert-card'); return e? {vis:e.getBoundingClientRect().height, html:''}:null})(),
   sticky: (()=>{const e=document.querySelector('.tj360-sticky-apply-bar'); return e? {vis:e.getBoundingClientRect().height, disp:getComputedStyle(e).display, html:''}:null})(),
   wpr: (()=>{try{return Notification.permission}catch(e){return 'n/a'}})(), header: (document.querySelector('.mobile-header, .mobile-menu-wrapper, #masthead .mobile-header')||{}).outerHTML?.slice(0,1500)}; }"""
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(**p.devices["Pixel 7"]); pg = c.new_page()
    for u in os.environ["CHECK_URLS"].split():
        pg.goto(u, wait_until="load", timeout=90000); pg.wait_for_timeout(4000)
        print(u.split('.com')[1], json.dumps(pg.evaluate(JS)))
    b.close()
