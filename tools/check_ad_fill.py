"""Do ads actually show? For each ad box: filled or unfilled, its height, and Google's auto ads."""
import json, os
from playwright.sync_api import sync_playwright
JS = """() => {
  const ins = [...document.querySelectorAll('ins.adsbygoogle')].map(i => ({status: i.getAttribute('data-ad-status') || i.getAttribute('data-adsbygoogle-status') || 'none',
      h: Math.round(i.getBoundingClientRect().height), iframe: !!i.querySelector('iframe'), auto: !!i.closest('.google-auto-placed'), anchor: (i.getAttribute('data-anchor-status')||'') }));
  return {script: !!document.querySelector('script[src*="adsbygoogle.js"]'), client: (document.querySelector('script[src*="adsbygoogle.js"]')||{src:''}).src.split('client=')[1] || '',
    count: ins.length, filled: ins.filter(i => i.status === 'filled').length, unfilled: ins.filter(i => i.status === 'unfilled').length, ins};
}"""
urls = os.environ["CHECK_URLS"].split()
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(**p.devices["Pixel 7"]); pg = c.new_page()
    for u in urls:
        pg.goto(u, wait_until="load", timeout=90000); pg.wait_for_timeout(9000)
        pg.mouse.wheel(0, 3000); pg.wait_for_timeout(3000)
        print(u.split('.com')[1], json.dumps(pg.evaluate(JS))[:900])
    b.close()
