"""List every form control on each page: id, type, label status and the text just before it."""
import os, re, html, urllib.request
for u in os.environ["CHECK_URLS"].split():
    h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode("utf-8", "replace")
    i0 = h.find("td-page-content"); body = h[i0:] if i0 > 0 else h
    labels_for = set(re.findall(r'<label[^>]*\bfor=["\']([^"\']+)', body))
    print("====", u, "labels:", len(labels_for))
    for m in re.finditer(r'<(input|select|textarea|button)\b([^>]*)>', body):
        tag, attrs = m.group(1), m.group(2)
        if re.search(r'type=["\']?(hidden|submit)', attrs) and tag == "input": continue
        g = lambda a: (re.search(r'\b%s=["\']([^"\']*)' % a, attrs) or [None, None])[1]
        idv = g("id"); before = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body[max(0, m.start() - 260):m.start()]))).strip()[-70:]
        # wrapped in label?
        open_lbl = body.rfind("<label", 0, m.start()); close_lbl = body.rfind("</label>", 0, m.start())
        wrapped = open_lbl > close_lbl
        status = "for" if idv in labels_for else ("wrap" if wrapped else ("aria" if g("aria-label") or g("aria-labelledby") else "NONE"))
        print(f"  {tag:8} id={idv} type={g('type')} cls={(g('class') or '')[:30]} label={status} | {before}")
    print("  scripts in page content:", len(re.findall(r"<script", body[:h.find('td-footer') if 'td-footer' in h else None])))
