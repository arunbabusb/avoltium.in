#!/usr/bin/env python3
"""Open the ten calculator pages on the live site like a phone and check them (read-only).

For each page: HTTP status, script errors, steps shown, steps with a "Basis" line,
page wider than the screen. Pump power also: the US$ / rupee price switch and the
cost in both currencies. Writes reports/calc_live_check.json and phone pictures in
reports/calc_screens/. Exits non-zero if any page fails.
"""
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = "https://www.avoltium.in"
SLUGS = ["pump-power-calculator", "npsh-calculator", "pipe-pressure-drop-calculator", "valve-cv-calculator",
         "pump-affinity-laws-calculator", "ro-recovery-calculator", "hydrogen-storage-calculator",
         "hydrogen-unit-converter", "pressure-head-converter", "tank-volume-calculator",
         "lcoh-calculator", "water-consumption-treatment-calculator", "electrolyzer-calculator"]
UA = "Mozilla/5.0 (Linux; Android 14; Pixel 8 Pro) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36 av-check"
OUT = Path("reports")


def main():
    (OUT / "calc_screens").mkdir(parents=True, exist_ok=True)
    rep, failed = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pages": {}}, []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for slug in SLUGS:
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            rec = {}
            try:
                resp = pg.goto(f"{SITE}/{slug}/?avfresh={int(time.time())}", wait_until="domcontentloaded", timeout=60000)
                rec["status"] = resp.status if resp else None
                pg.wait_for_timeout(4000)
                rec.update(pg.evaluate("""() => { const l = [...document.querySelectorAll('.avs li')];
                  return {steps: l.length, with_basis: l.filter(x => x.querySelector('.ref')).length,
                          other_refs: document.querySelectorAll('#avt-lcoh .ref, #avt-water .ref, #avt-ely .ref').length,
                          related: !!document.querySelector('.avx-rel'), scroll_w: document.documentElement.scrollWidth}; }"""))
                if slug == "pump-power-calculator":
                    rec["cost_usd"] = pg.inner_text("#pp-co")
                    rec["hint"] = pg.inner_text("#pp-chint") if pg.query_selector("#pp-chint") else None
                    if pg.query_selector("#pp-cur"):
                        pg.select_option("#pp-cur", "inr")
                        pg.wait_for_timeout(200)
                        rec["price_inr"] = pg.input_value("#pp-c")
                        rec["cost_inr"] = pg.inner_text("#pp-co")
                        pg.select_option("#pp-cur", "usd")
                pg.screenshot(path=str(OUT / "calc_screens" / f"{slug}.png"), full_page=False)
            except Exception as e:  # keep checking the others
                rec["error"] = str(e)[:300]
            rec["errors"] = errs
            new_style = slug in ("lcoh-calculator", "water-consumption-treatment-calculator", "electrolyzer-calculator")
            ok = (rec.get("status") == 200 and not errs and "error" not in rec and rec.get("scroll_w", 999) <= 390
                  and (rec.get("other_refs", 0) > 0 if new_style else (rec.get("steps", 0) > 0 and rec["with_basis"] == rec["steps"])))
            rec["ok"] = ok
            if not ok:
                failed.append(slug)
            rep["pages"][slug] = rec
            print(slug, json.dumps(rec, ensure_ascii=False))
            ctx.close()
        b.close()
    rep["failed"] = failed
    (OUT / "calc_live_check.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    if failed:
        print("::error::pages failing the check:", failed)
        sys.exit(1)


if __name__ == "__main__":
    main()
