"""Fix C: show the cookie box as soon as its HTML arrives, with the plugin's own text, colours and position
classes, instead of waiting for the plugin's script after every other deferred script. The plugin still runs
later and sets the same things. Returning visitors with a consent cookie: nothing changes.
Usage: cookiefix.py preview|live|off"""
import sys, time, json, requests
sys.path.insert(0, 'tools/speedfix'); import run as R
from playwright.sync_api import sync_playwright
NAME = "Avoltium speed fix: cookie box shown sooner"
CODE = r"""
// Avoltium speed fix (Dec 2026): the cookie box appears as soon as the page arrives, with the plugin's own
// words, colours and corner, instead of after all the other page scripts. The cookie plugin then runs as
// before and sets the same things. Visitors who already chose (consent cookie set) are left to the plugin.
// Undo: switch this snippet off, then purge the cache.
add_action('wp_footer', function () {
    if (is_admin() || is_user_logged_in()) { return; }
    if (!(__LIVE__ || (isset($_GET['avfix']) && $_GET['avfix'] === '1'))) { return; }
    echo '<script data-no-optimize="1" data-no-defer="1" data-cfasync="false">(function(){try{'
        . 'if(/(?:^|;\\s*)cookieadmin_consent=/.test(document.cookie))return;'
        . 'var s=document.getElementById("cookieadmin_js-js-extra"),c=document.querySelector(".cookieadmin_law_container");if(!s||!c)return;'
        . 'var b=(s.getAttribute("src")||"").split("base64,")[1];if(!b)return;'
        . 'var t=decodeURIComponent(escape(atob(b))),p=JSON.parse(t.slice(t.indexOf("{"),t.lastIndexOf("}")+1));'
        . 'if(!p||p.cookieadmin_layout==="popup")return;'
        . 'for(var k in p){var v=p[k];if(typeof v!=="string")continue;var y=0,e=k;'
        . 'if(k.indexOf("_bg_color")>-1){e=k.replace("_bg_color","");y=1}else if(k.indexOf("_border_color")>-1){e=k.replace("_border_color","");y=2}else if(k.indexOf("_color")>-1){e=k.replace("_color","");y=3}'
        . 'var l=[],d=document.getElementById(e),g=document.getElementsByClassName(e);if(d)l=[d];if(g.length)l=g;'
        . 'for(var i=0;i<l.length;i++){var n=l[i];if(y==3)n.style.color=v;else if(y==2)n.style.borderColor=v;else if(y==1)n.style.backgroundColor=v;else n.innerHTML=v}}'
        . 'if(p.cookieadmin_position)p.cookieadmin_position.split("_").forEach(function(x){c.classList.add("cookieadmin_"+x)});'
        . 'c.classList.add("cookieadmin_"+p.cookieadmin_layout);c.style.display="block";'
        . '}catch(x){}})();</script>';
}, 9999);
"""
def code(live): return CODE.replace('__LIVE__', 'true' if live else 'false').strip() + "\n"
def install(live):
    ex = next((s for s in R.listing() if s['name'] == NAME), None)
    payload = {"name": NAME, "code": code(live), "scope": "global", "priority": 10, "active": True}
    r = requests.put(f"{R.CS}/{ex['id']}", auth=R.AUTH, json=payload, timeout=120, headers=R.H) if ex else requests.post(R.CS, auth=R.AUTH, json=payload, timeout=120, headers=R.H)
    j = r.json(); print('snippet', j.get('id'), 'live' if live else 'preview', 'active', j.get('active'))
    if r.status_code not in (200, 201) or not j.get('active'): raise SystemExit('install failed')
def off():
    ex = next((s for s in R.listing() if s['name'] == NAME), None)
    if ex: requests.put(f"{R.CS}/{ex['id']}", auth=R.AUTH, json={**{k: ex[k] for k in ('name', 'code', 'scope', 'priority')}, 'active': False}, timeout=120, headers=R.H); print('switched off', ex['id'])
    R.purge()
STATE = """() => { const c = document.querySelector('.cookieadmin_law_container'); if (!c) return null; const r = c.getBoundingClientRect(); const cs = getComputedStyle(c);
  const inside = c.querySelector('.cookieadmin_consent_inside'); return {display: cs.display, cls: c.className, box: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)],
  html: c.innerHTML.length, text: c.innerText.replace(/\\s+/g, ' ').slice(0, 160), bg: inside ? getComputedStyle(inside).backgroundColor : null,
  shownAt: (performance.getEntriesByType('largest-contentful-paint') || []).length}; }"""
def check(ctx, url, consent=False):
    if consent: ctx.add_cookies([{'name': 'cookieadmin_consent', 'value': '%7B%22consent%22%3A%7B%22necessary%22%3Atrue%7D%2C%22action%22%3A%7B%22necessary%22%3Atrue%7D%7D', 'url': R.SITE}])
    pg = ctx.new_page(); pg.route('**/*', lambda r: r.abort() if R.ADS.search(r.request.url) else r.continue_())
    pg.add_init_script("""window.__boxAt = null; new MutationObserver(() => { const c = document.querySelector('.cookieadmin_law_container'); if (c && window.__boxAt === null && getComputedStyle(c).display !== 'none') window.__boxAt = Math.round(performance.now()); }).observe(document, {subtree: true, childList: true, attributes: true});""")
    pg.goto(url, wait_until='load', timeout=120000); pg.wait_for_timeout(3000)
    st = pg.evaluate(STATE); st['boxAt_ms'] = pg.evaluate('window.__boxAt'); st['dcl_ms'] = pg.evaluate("Math.round(performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd)")
    pg.close(); ctx.clear_cookies(); return st
if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'off': off(); sys.exit(0)
    install(live=False); R.purge()
    bad = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for phone in (True, False):
            ctx = br.new_context(**(dict(p.devices['Pixel 7']) if phone else {'viewport': {'width': 1366, 'height': 900}}))
            for path in ['/pump-power-calculator/', '/', '/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/', '/free-courses/']:
                t = str(int(time.time() * 1000)); u0 = R.SITE + path + '?avfix=0&r=' + t; u1 = R.SITE + path + '?avfix=1&r=' + t
                check(ctx, u0); check(ctx, u1)   # warm the page cache
                a = check(ctx, u0); b = check(ctx, u1); ac = check(ctx, u0, True); bc = check(ctx, u1, True)
                same = all(a[k] == b[k] for k in ('display', 'cls', 'box', 'html', 'text', 'bg'))
                hidden_ok = ac['display'] == 'none' and bc['display'] == 'none'
                print(json.dumps({'phone': phone, 'page': path, 'same_box': same, 'consent_hidden': hidden_ok, 'shown_at_ms_without': a['boxAt_ms'], 'with': b['boxAt_ms'], 'dcl_without': a['dcl_ms'], 'dcl_with': b['dcl_ms'],
                                  **({} if same else {'without': a, 'with_fix': b})}))
                if not (same and hidden_ok): bad.append((phone, path))
            ctx.close()
        br.close()
    if bad: print('COOKIE BOX DIFFERS', bad, '- switching off'); off(); sys.exit(1)
    print('COOKIE BOX SAME, consent respected')
    look = R.compare('cookie')
    if look: print('PAGE LOOK DIFFERS', look, '- switching off'); off(); sys.exit(1)
    print('PAGE LOOK SAME')
    if mode == 'live':
        install(live=True); R.purge(); print('LIVE OK')
