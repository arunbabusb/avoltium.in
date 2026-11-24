"""Same page, same browser: title brightness in a normal view versus a full-page capture (with and without the card CSS)."""
import os, io, subprocess, sys
subprocess.run([sys.executable, '-m', 'pip', 'install', '--quiet', 'pillow'], check=True)
from PIL import Image
from playwright.sync_api import sync_playwright
base = os.environ["CHECK_URLS"].split()[0]
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0 Safari/537.36"
def count(im): return sum(1 for p in im.convert('RGB').getdata() if min(p) > 235)
with sync_playwright() as p:
    b = p.chromium.launch()
    for q in ("", "?av_cards_off=1"):
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1, is_mobile=False, user_agent=UA)
        pg = ctx.new_page(); pg.goto(base + q, wait_until="load", timeout=60000); pg.wait_for_timeout(3500)
        el = pg.query_selector('.td-big-grid-flex-post-3 .entry-title'); bb = el.bounding_box()
        view = count(Image.open(io.BytesIO(el.screenshot())))
        pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(300)
        full = Image.open(io.BytesIO(pg.screenshot(full_page=True)))
        y0 = bb['y'] + pg.evaluate("window.scrollY")
        crop = count(full.crop((int(bb['x']), int(bb['y']), int(bb['x'] + bb['width']), int(bb['y'] + bb['height']))))
        vp = count(Image.open(io.BytesIO(pg.screenshot())).crop((int(bb['x']), int(bb['y']), int(bb['x'] + bb['width']), int(bb['y'] + bb['height']))))
        print(f"CMP {q or 'cards ON'}: element shot {view} | viewport shot {vp} | full-page shot {crop}")
        ctx.close()
    b.close()
