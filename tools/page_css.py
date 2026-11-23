"""For each URL: CSS rules in the page that use the old navy/teal/blue palette, and inline styles in the content that do."""
import os, re, urllib.request
OLD = re.compile(r"#0b1f33|#0b2d4d|#0b4f5c|#0b8a7a|#1d6fd6|#0b6e6e|#0b4f8a|#0f4c81|#2563eb|#0056b3|#3b82f6|#10b981|linear-gradient", re.I)
for u in os.environ["CHECK_URLS"].split():
    h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
    print("=====", u)
    seen = set()
    for blk in re.findall(r"<style[^>]*id=[\"']?([^\"' >]*)[^>]*>(.*?)</style>", h, re.S | re.I):
        sid, css = blk
        for rule in re.findall(r"([^{}]{1,200})\{([^{}]*)\}", css):
            if OLD.search(rule[1]) and re.search(r"\.av-|\.lp-|\.ap-|\.pg-|\.wp-block|tdb-menu|current|cat|sibling", rule[0]):
                key = (sid, rule[0].strip()[:90])
                if key in seen: continue
                seen.add(key)
                print(f"CSS [{sid[:28]}] {rule[0].strip()[:110]} {{ {rule[1].strip()[:150]} }}")
    for m in re.finditer(r'<(\w+)([^>]*?)style="([^"]*)"', h):
        if OLD.search(m.group(3)):
            cls = re.search(r'class="([^"]*)"', m.group(2))
            print(f"INLINE <{m.group(1)} class={cls.group(1)[:50] if cls else ''}> {m.group(3)[:160]}")
