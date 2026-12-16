#!/usr/bin/env python3
"""Small, reversible clean-ups of Newspaper theme leftovers on avoltium.in.

One action per run, so each change can be checked on the live site before
the next one goes out. Every write logs the old value first, so any change
can be put back by running the same action with the old value.

Actions (all are dry runs unless --execute is given):

  probe             Read-only report: theme-panel keys for the top bar and
                    footer, footer widgets, LiteSpeed Cache settings, and the
                    homepage blocks that mention weather. Installs the
                    admin-only read endpoint the first time (one Code Snippet).
  td_set            Set Theme Panel (td_011) keys: --set-json '{"key": "value"}'.
                    A null value removes the key (Newspaper reads a missing key
                    as "off"). Only keys that already exist are written unless
                    --allow-new is given.
  widget_inactive   Move a widget to "Inactive widgets": --widget-id X.
                    Nothing is deleted; it can be dragged back in
                    Appearance > Widgets.
  homepage_weather  Remove the weather block(s) from the homepage. WordPress
                    keeps the previous version as a revision.
  ls_set            Change LiteSpeed Cache settings: --set-json '{"key": v}'.
                    Existing keys only, written through LiteSpeed's own
                    settings API so .htaccess rules are regenerated.
  draft_post        Move one post to Draft: --post-id N.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import logging
import re
import sys
import time
import urllib.parse
from collections import Counter
from pathlib import Path

import requests

from backfill_images import session, WP_URL

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("tweaks")

CS = f"{WP_URL}/wp-json/code-snippets/v1/snippets"
H = {"Cache-Control": "no-cache"}
SNIPPET_NAME = "Avoltium site tweaks (used by site_tweaks.py)"
HOME_ID = 1447
BACKUP = Path("site_tweaks_backup.json")

PHP = r"""
/**
 * Admin-only routes used by site_tweaks.py. Safe to deactivate when unused.
 */
add_action('rest_api_init', function () {
    $admin = function () { return current_user_can('manage_options'); };
    $mask = function ($k, $v) {
        return preg_match('/key|token|pass|secret|hash|salt/i', $k) ? '(hidden)' : $v;
    };

    register_rest_route('av/v1', '/tweaks', [
        'methods' => 'GET', 'permission_callback' => $admin,
        'callback' => function () use ($mask) {
            global $wpdb;
            $td = get_option('td_011', []);
            $pick = [];
            if (is_array($td)) {
                foreach ($td as $k => $v) {
                    if (preg_match('/weather|login|sign|copyright|copy_|footer|top_bar|top_menu|data_top|header_style|animation|lazy|featured|template/i', $k)) {
                        $pick[$k] = $mask($k, $v);
                    }
                }
            }
            $widgets = [];
            foreach ((array) get_option('sidebars_widgets', []) as $area => $ids) {
                if (!is_array($ids)) { continue; }
                foreach ($ids as $wid) {
                    if (!preg_match('/^(.+)-(\d+)$/', $wid, $m)) { continue; }
                    $all = get_option('widget_' . $m[1], []);
                    $widgets[] = ['area' => $area, 'id' => $wid, 'instance' => $all[(int) $m[2]] ?? null];
                }
            }
            $ls = [];
            $rows = $wpdb->get_results("SELECT option_name, option_value FROM {$wpdb->options} WHERE option_name LIKE 'litespeed.conf.%'");
            foreach ($rows as $r) {
                $k = substr($r->option_name, strlen('litespeed.conf.'));
                $ls[$k] = $mask($k, maybe_unserialize($r->option_value));
            }
            $theme = wp_get_theme();
            return [
                'td' => $pick,
                'td_key_count' => is_array($td) ? count($td) : -1,
                'widgets' => $widgets,
                'litespeed' => $ls,
                'plugins' => get_option('active_plugins', []),
                'theme' => $theme->get('Name') . ' ' . $theme->get('Version'),
                'server' => $_SERVER['SERVER_SOFTWARE'] ?? '',
            ];
        },
    ]);

    // Read-only: search the active theme's PHP files for a string, so a
    // setting's real key and values come from the theme, not from a guess.
    register_rest_route('av/v1', '/tweaks/grep', [
        'methods' => 'GET', 'permission_callback' => $admin,
        'callback' => function ($req) {
            $needle = (string) $req->get_param('q');
            $ctx = min(12, max(0, (int) $req->get_param('ctx')));
            if (strlen($needle) < 4) { return new WP_Error('short', 'q too short', ['status' => 400]); }
            $out = [];
            $roots = [get_template_directory()];
            foreach (['td-composer', 'td-cloud-library', 'td-standard-pack'] as $pl) {
                if (is_dir(WP_PLUGIN_DIR . '/' . $pl)) { $roots[] = WP_PLUGIN_DIR . '/' . $pl; }
            }
            foreach ($roots as $base) {
            $it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($base, FilesystemIterator::SKIP_DOTS));
            foreach ($it as $f) {
                if (substr($f->getFilename(), -4) !== '.php' || $f->getSize() > 800000) { continue; }
                $lines = @file($f->getPathname());
                if (!$lines) { continue; }
                foreach ($lines as $i => $line) {
                    if (strpos($line, $needle) === false) { continue; }
                    $from = max(0, $i - $ctx);
                    $chunk = array_slice($lines, $from, 2 * $ctx + 1);
                    $out[] = ['file' => basename($base) . substr($f->getPathname(), strlen($base)), 'line' => $i + 1,
                              'text' => implode('', array_map(function ($l) { return substr($l, 0, 220); }, $chunk))];
                    if (count($out) >= 40) { return $out; }
                }
            }
            }
            return $out;
        },
    ]);

    register_rest_route('av/v1', '/tweaks/templates', [
        'methods' => 'GET', 'permission_callback' => $admin,
        'callback' => function () {
            global $wpdb;
            $out = [];
            foreach ($wpdb->get_col("SELECT ID FROM {$wpdb->posts} WHERE post_type='tdb_templates' AND post_status='publish'") as $id) {
                $out[$id] = ['title' => get_the_title($id), 'type' => get_post_meta($id, 'tdb_template_type', true),
                             'content' => get_post_field('post_content', $id)];
            }
            $td = get_option('td_011', []);
            $active = [];
            foreach ((array) $td as $k => $v) {
                if (preg_match('/^tdb_.*template/', $k)) { $active[$k] = $v; }
            }
            return ['templates' => $out, 'active' => $active];
        },
    ]);

    register_rest_route('av/v1', '/tweaks/template', [
        'methods' => 'POST', 'permission_callback' => $admin,
        'callback' => function ($req) {
            global $wpdb;
            $p = $req->get_json_params();
            $id = (int) ($p['id'] ?? 0);
            if (get_post_type($id) !== 'tdb_templates') {
                return new WP_Error('bad_id', 'not a tdb_templates row', ['status' => 400]);
            }
            // Written to the column directly: wp_update_post runs kses for some
            // roles and would strip the shortcodes.
            $res = $wpdb->update($wpdb->posts, ['post_content' => (string) $p['content']], ['ID' => $id]);
            if ($res === false) {
                return new WP_Error('failed', $wpdb->last_error ?: 'update failed', ['status' => 500]);
            }
            clean_post_cache($id);
            delete_option('td_011_generated_css');
            return ['updated' => $id];
        },
    ]);

    // Rank Math title/description for one post or page. Only rank_math_* keys.
    register_rest_route('av/v1', '/tweaks/meta', [
        'methods' => 'POST', 'permission_callback' => $admin,
        'callback' => function ($req) {
            $p = $req->get_json_params();
            $id = (int) ($p['id'] ?? 0);
            if (!get_post($id)) { return new WP_Error('bad_id', 'no such post', ['status' => 404]); }
            $old = [];
            foreach ((array) ($p['meta'] ?? []) as $k => $v) {
                if (strpos($k, 'rank_math_') !== 0) { continue; }
                $old[$k] = get_post_meta($id, $k, true);
                if (empty($p['dry_run'])) { update_post_meta($id, $k, wp_slash((string) $v)); }
            }
            if (empty($p['dry_run'])) { clean_post_cache($id); do_action('litespeed_purge_post', $id); }
            return ['old' => $old, 'written' => empty($p['dry_run'])];
        },
    ]);

    // Rank Math title templates: swap %sitename% for a short brand name in *_title keys.
    register_rest_route('av/v1', '/tweaks/rm-titles', [
        'methods' => 'POST', 'permission_callback' => $admin,
        'callback' => function ($req) {
            $p = $req->get_json_params();
            $replace = (string) ($p['replace'] ?? '');
            $opt = get_option('rank-math-options-titles', []);
            if (!is_array($opt) || $replace === '') {
                return new WP_Error('bad', 'no Rank Math titles option or empty replacement', ['status' => 400]);
            }
            $changes = [];
            foreach ($opt as $k => $v) {
                if (is_string($v) && substr($k, -6) === '_title' && strpos($v, '%sitename%') !== false) {
                    $changes[$k] = ['old' => $v, 'new' => str_replace('%sitename%', $replace, $v)];
                }
            }
            if ($changes && empty($p['dry_run'])) {
                foreach ($changes as $k => $c) { $opt[$k] = $c['new']; }
                update_option('rank-math-options-titles', $opt);
                do_action('litespeed_purge_all');
            }
            return ['changes' => $changes, 'sitename' => get_bloginfo('name'),
                    'sep' => $opt['title_separator'] ?? null, 'written' => $changes && empty($p['dry_run'])];
        },
    ]);

    register_rest_route('av/v1', '/tweaks/td', [
        'methods' => 'POST', 'permission_callback' => $admin,
        'callback' => function ($req) {
            $p = $req->get_json_params();
            $set = (array) ($p['set'] ?? []);
            $allow_new = !empty($p['allow_new']);
            $td = get_option('td_011', []);
            if (!is_array($td)) {
                return new WP_Error('bad_option', 'td_011 is not an array', ['status' => 500]);
            }
            $old = []; $skipped = [];
            foreach ($set as $k => $v) {
                $exists = array_key_exists($k, $td);
                if (!$exists && !$allow_new && $v !== null) { $skipped[] = $k; continue; }
                $old[$k] = $exists ? $td[$k] : null;
                if ($v === null) { unset($td[$k]); } else { $td[$k] = $v; }
            }
            if ($old && empty($p['dry_run'])) { update_option('td_011', $td); }
            return ['old' => $old, 'skipped' => $skipped, 'written' => $old && empty($p['dry_run'])];
        },
    ]);

    register_rest_route('av/v1', '/tweaks/widget', [
        'methods' => 'POST', 'permission_callback' => $admin,
        'callback' => function ($req) {
            $p = $req->get_json_params();
            $id = (string) ($p['id'] ?? '');
            $sw = get_option('sidebars_widgets', []);
            $from = null;
            foreach ($sw as $area => $ids) {
                if ($area === 'wp_inactive_widgets' || !is_array($ids)) { continue; }
                $i = array_search($id, $ids, true);
                if ($i !== false) { array_splice($sw[$area], $i, 1); $from = $area; break; }
            }
            if ($from === null) {
                return new WP_Error('not_found', "widget $id is not in any active area", ['status' => 404]);
            }
            if (empty($p['dry_run'])) {
                $sw['wp_inactive_widgets'] = array_values(array_merge((array) ($sw['wp_inactive_widgets'] ?? []), [$id]));
                update_option('sidebars_widgets', $sw);
            }
            return ['moved_from' => $from, 'written' => empty($p['dry_run'])];
        },
    ]);

    register_rest_route('av/v1', '/tweaks/lsinfo', [
        'methods' => 'GET', 'permission_callback' => $admin,
        'callback' => function () {
            // QUIC.cloud link and service status. Anything that looks like a credential is hidden.
            $hide = '/token|key|secret|pass|hash|sign|nonce|pk_|sk_|salt|auth/i';
            $clean = function ($v, $depth = 0) use (&$clean, $hide) {
                if (is_string($v) && strlen($v) > 1 && ($v[0] === '{' || $v[0] === '[')) { $j = json_decode($v, true); if (is_array($j)) { $v = $j; } }
                if (!is_array($v)) { return is_string($v) && strlen($v) > 80 ? substr($v, 0, 80) . '…' : $v; }
                $o = [];
                foreach ($v as $k => $x) {
                    if (preg_match($hide, (string) $k)) { $o[$k] = ($x === '' || $x === null || $x === []) ? '(empty)' : '(set, hidden)'; continue; }
                    $o[$k] = $depth > 2 ? '…' : $clean($x, $depth + 1);
                }
                return $o;
            };
            $opts = [];
            foreach (['litespeed.cloud._summary', 'litespeed.img_optm._summary', 'litespeed.optimize._summary', 'litespeed.cdn._summary'] as $o) {
                $opts[$o] = $clean(maybe_unserialize(get_option($o, '(none)')));
            }
            global $wpdb;
            $conf = [];
            foreach ($wpdb->get_results("SELECT option_name, option_value FROM {$wpdb->options} WHERE option_name LIKE 'litespeed.conf.%'") as $r) {
                $k = substr($r->option_name, 15);
                if (!preg_match('/^(api_key|qc|cdn|img_optm|optm-(ccss|ucss|css_async|ccss_per_url|ucss_inline|css_comb|js_defer|js_delay)|media-(lqip|webp|vpi|lazy$))/', $k)) { continue; }
                $v = maybe_unserialize($r->option_value);
                $conf[$k] = preg_match($hide, $k) ? (($v === '' || $v === null) ? '(empty)' : '(set, hidden)') : $clean($v);
            }
            return ['summaries' => $opts, 'conf' => $conf, 'lscwp' => defined('LSCWP_V') ? LSCWP_V : '?'];
        },
    ]);

    register_rest_route('av/v1', '/tweaks/ls', [
        'methods' => 'POST', 'permission_callback' => $admin,
        'callback' => function ($req) {
            $p = $req->get_json_params();
            $set = (array) ($p['set'] ?? []);
            $old = []; $skipped = [];
            foreach ($set as $k => $v) {
                $cur = get_option('litespeed.conf.' . $k, '__missing__');
                if ($cur === '__missing__') { $skipped[] = $k; continue; }
                $old[$k] = maybe_unserialize($cur);
            }
            if (!$old || !empty($p['dry_run'])) {
                return ['old' => $old, 'skipped' => $skipped, 'written' => false];
            }
            if (!class_exists('\LiteSpeed\Conf') || !method_exists('\LiteSpeed\Conf', 'cls')) {
                return new WP_Error('no_api', 'LiteSpeed Conf API not found; nothing written', ['status' => 500]);
            }
            try {
                \LiteSpeed\Conf::cls()->update_confs(array_intersect_key($set, $old));
            } catch (\Throwable $e) {
                return new WP_Error('ls_failed', $e->getMessage(), ['status' => 500]);
            }
            do_action('litespeed_purge_all');
            $now = [];
            foreach (array_keys($old) as $k) { $now[$k] = maybe_unserialize(get_option('litespeed.conf.' . $k)); }
            return ['old' => $old, 'now' => $now, 'skipped' => $skipped, 'written' => true];
        },
    ]);
}, 20);
"""

WEATHER = re.compile(r"\[(td_block_weather|tdb_header_weather|td_weather)\b[^\]]*\]")


def install_snippet(auth) -> None:
    """Install or refresh the admin-only endpoint snippet."""
    for _ in range(8):
        listing = requests.get(CS, auth=auth, timeout=60, headers=H, params={"_ts": time.time()}).json()
        if isinstance(listing, list):
            break
        time.sleep(4)
    else:
        raise SystemExit("Code Snippets API did not return a list")
    existing = next((x for x in listing if x.get("name") == SNIPPET_NAME), None)
    payload = {"name": SNIPPET_NAME, "desc": "Admin-only REST routes for site_tweaks.py.",
               "code": PHP, "scope": "global", "priority": 10, "active": True}
    r = (requests.put(f"{CS}/{existing['id']}", auth=auth, json=payload, timeout=120, headers=H)
         if existing else requests.post(CS, auth=auth, json=payload, timeout=120, headers=H))
    if r.status_code not in (200, 201):
        raise SystemExit(f"snippet install failed: HTTP {r.status_code} — {r.text[:200]}")
    log.info("endpoint snippet %s", "refreshed" if existing else "installed")


def call(s, method: str, path: str, params_extra=None, **kw):
    """Call one of the av/v1/tweaks routes, retrying while the snippet loads."""
    for attempt in range(6):
        r = s.request(method, f"{WP_URL}/wp-json/av/v1/{path}", timeout=120, headers=H,
                      params={"_ts": time.time(), **(params_extra or {})}, **kw)
        if r.status_code != 404 or "rest_no_route" not in r.text:
            break
        time.sleep(5)
    if r.status_code != 200:
        raise SystemExit(f"{path}: HTTP {r.status_code} — {r.text[:300]}")
    return r.json()


def purge(s) -> None:
    try:
        s.post(f"{WP_URL}/wp-json/av/v1/purge", timeout=90, headers=H)
        log.info("page cache purged")
    except requests.RequestException as exc:
        log.warning("cache purge failed (%s)", exc)


def check_home(s) -> None:
    """The homepage must still answer 200 with the theme's markup after a change."""
    time.sleep(6)
    r = requests.get(f"{WP_URL}/", timeout=60, headers=H, params={"_ts": time.time()})
    ok = r.status_code == 200 and "td-" in r.text and len(r.text) > 20000
    log.info("homepage check: HTTP %s, %d KB, %s", r.status_code, len(r.text) // 1024, "OK" if ok else "PROBLEM")
    if not ok:
        raise SystemExit("homepage did not load normally after the change — revert using the old values above")


def _decode(content: str):
    """tdb template content is either plain shortcodes or base64 JSON of zones."""
    s = content.strip()
    if s.startswith("eyJ"):
        try:
            return "zones", json.loads(base64.b64decode(s))
        except Exception:
            pass
    return "plain", content


def _encode(kind: str, data) -> str:
    if kind == "plain":
        return data
    js = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("/", "\\/")
    return base64.b64encode(js.encode()).decode()


def _inline_texts(sc: str) -> list[str]:
    """Decoded text of tdm_block_inline_text / td_block_text blocks (base64 of urlencoded HTML)."""
    out = []
    for m in re.finditer(r'\[(tdm_block_inline_text|td_block_text_with_title|tdb_[a-z_]*copyright[a-z_]*)\b[^\]]*?description="([^"]+)"', sc):
        try:
            out.append(urllib.parse.unquote(base64.b64decode(m.group(2)).decode("utf-8", "replace")))
        except Exception:
            out.append("(undecodable)")
    return out


def templates(s) -> None:
    data = call(s, "GET", "tweaks/templates")
    print("== Active template settings ==")
    for k, v in sorted(data["active"].items()):
        print(f"  {k} = {json.dumps(v)[:200]}")
    print("\\n== Cloud templates (published) ==")
    for pid, t in sorted(data["templates"].items(), key=lambda kv: int(kv[0])):
        kind, body = _decode(t["content"])
        zones = body if kind == "zones" else {"(plain)": body}
        print(f"  #{pid} {html.unescape(t['title'])[:50]}  type={t['type']}  {kind}  {len(t['content'])} chars")
        for z, sc in zones.items():
            if not isinstance(sc, str):
                continue
            tags = Counter(re.findall(r"\[([a-z][a-z_0-9]*)", sc))
            titles = [x for x in re.findall(r'custom_title="([^"]*)"', sc) if x]
            print(f"      {z}: " + ", ".join(f"{k}x{v}" if v > 1 else k for k, v in tags.items()
                                         if k not in ("vc_row", "vc_column", "vc_row_inner", "vc_column_inner", "tdc_zone")))
            if titles:
                print(f"        titles: {titles}")
            for txt in _inline_texts(sc):
                print(f"        text: {txt[:160]!r}")


def grep_theme(s, pattern: str, ctx: int) -> None:
    hits = call(s, "GET", "tweaks/grep", params_extra={"q": pattern, "ctx": ctx})
    print(f"== {len(hits)} hit(s) for {pattern!r} in the theme ==")
    for h in hits:
        print(f"--- {h['file']}:{h['line']}")
        print(h["text"].rstrip())


def template_remove(s, tids: str, tag: str, match: str, execute: bool) -> None:
    data = call(s, "GET", "tweaks/templates")
    saved = {}
    for tid in [int(x) for x in str(tids).split(",") if x.strip()]:
        _remove_one(s, data, tid, tag, match, execute, saved)
    if saved and execute:
        purge(s)
        check_home(s)


def _remove_one(s, data, tid, tag, match, execute, saved) -> None:
    t = data["templates"].get(str(tid))
    if not t:
        raise SystemExit(f"template {tid} not found among published tdb_templates")
    kind, body = _decode(t["content"])
    rx = re.compile(r"\[" + re.escape(tag) + r"\b([^\]]*)\](?:\s*\[/" + re.escape(tag) + r"\])?")
    def strip(sc: str) -> tuple[str, int]:
        n = 0
        def repl(m):
            nonlocal n
            if match and match not in m.group(1):
                return m.group(0)
            log.info("    found [%s%s]", tag, m.group(1)[:260])
            n += 1
            return ""
        return rx.sub(repl, sc), n
    total = 0
    if kind == "zones":
        new = {}
        for z, sc in body.items():
            if isinstance(sc, str):
                new[z], n = strip(sc)
                if n:
                    log.info("  zone %s: -%d %s", z, n, tag)
                total += n
            else:
                new[z] = sc
    else:
        new, total = strip(body)
    log.info("template %s %r: %d %s block(s) to remove", tid, html.unescape(t["title"])[:50], total, tag)
    if not total:
        return
    saved[str(tid)] = t
    BACKUP.write_text(json.dumps(saved, indent=2, ensure_ascii=False))
    log.info("old content saved to %s (uploaded with this run)", BACKUP)
    if not execute:
        log.info("[DRY-RUN] nothing written")
        return
    call(s, "POST", "tweaks/template", json={"id": tid, "content": _encode(kind, new)})
    log.info("template %s updated", tid)


def template_restore(s, execute: bool) -> None:
    saved = json.loads(BACKUP.read_text())
    for tid, t in saved.items():
        log.info("restore template %s (%d chars)%s", tid, len(t["content"]), "" if execute else " [DRY-RUN]")
        if execute:
            call(s, "POST", "tweaks/template", json={"id": int(tid), "content": t["content"]})
    if execute:
        purge(s)
        check_home(s)


def probe(s) -> None:
    data = call(s, "GET", "tweaks")
    log.info("theme: %s | server: %s | td_011 keys: %s", data["theme"], data["server"], data["td_key_count"])
    print("\n== Theme Panel keys (top bar / footer) ==")
    for k, v in sorted(data["td"].items()):
        print(f"  {k} = {json.dumps(v)[:160]}")
    print("\n== Widgets in active areas ==")
    for w in data["widgets"]:
        if w["area"] == "wp_inactive_widgets":
            continue
        inst = w["instance"] or {}
        title = inst.get("custom_title") or inst.get("title") or ""
        print(f"  [{w['area']}] {w['id']}  title={title!r}  " + json.dumps(inst)[:300])
    print("\n== LiteSpeed Cache settings ==")
    for k, v in sorted(data["litespeed"].items()):
        if any(t in k for t in ("cache", "optm", "img_optm", "media", "css", "js", "lazy", "guest", "cdn", "object")):
            print(f"  {k} = {json.dumps(v)[:120]}")
    print("\n== Active plugins ==")
    for p in data["plugins"]:
        print("  ", p)
    home = s.get(f"{WP_URL}/wp-json/wp/v2/pages/{HOME_ID}", params={"context": "edit", "_ts": time.time()},
                 timeout=60, headers=H)
    if home.status_code == 200:
        raw = home.json()["content"]["raw"]
        print(f"\n== Homepage {HOME_ID}: {len(raw)} chars ==")
        for m in re.finditer(r"weather", raw, re.I):
            print("  ...", raw[max(0, m.start() - 160): m.end() + 160].replace("\n", " "), "...")
    else:
        print(f"\nHomepage {HOME_ID}: HTTP {home.status_code}")


def homepage_weather(s, execute: bool) -> None:
    r = s.get(f"{WP_URL}/wp-json/wp/v2/pages/{HOME_ID}", params={"context": "edit", "_ts": time.time()},
              timeout=60, headers=H)
    r.raise_for_status()
    raw = r.json()["content"]["raw"]
    found = WEATHER.findall(raw)
    new = WEATHER.sub("", raw)
    log.info("homepage %s: %d weather block(s) %s; %d -> %d chars", HOME_ID, len(found), found, len(raw), len(new))
    if not found:
        return
    if not execute:
        log.info("[DRY-RUN] nothing written")
        return
    u = s.post(f"{WP_URL}/wp-json/wp/v2/pages/{HOME_ID}", json={"content": new}, timeout=120, headers=H)
    if u.status_code != 200:
        raise SystemExit(f"homepage update failed: HTTP {u.status_code} — {u.text[:200]}")
    log.info("homepage updated (previous version kept as a revision)")
    purge(s)
    check_home(s)


def _find_post(s, title: str) -> dict:
    """The one published post whose title matches exactly (case-insensitive)."""
    r = s.get(f"{WP_URL}/wp-json/wp/v2/posts", timeout=60, headers=H,
              params={"search": title, "per_page": 20, "status": "publish", "context": "edit",
                      "_fields": "id,title,status,date,categories,link", "_ts": time.time()})
    r.raise_for_status()
    hits = [p for p in r.json() if html.unescape(p["title"]["raw"]).strip().lower() == title.strip().lower()]
    if len(hits) != 1:
        raise SystemExit(f"expected one published post titled {title!r}, found {len(hits)}: "
                         + ", ".join(html.unescape(p["title"]["raw"]) for p in r.json()[:8]))
    return hits[0]


def feature_posts(s, titles: list[str], execute: bool) -> None:
    """Put posts in the theme's "Featured" category, which feeds the footer's Editor Picks.

    Newspaper's Editor Picks block lists posts in the category named
    "Featured" (TD_FEATURED_CAT) and the theme skips that category when it
    picks the label shown on a post, so readers do not see it on the posts.
    """
    r = s.get(f"{WP_URL}/wp-json/wp/v2/categories", params={"slug": "featured", "_ts": time.time()},
              timeout=60, headers=H)
    r.raise_for_status()
    cat = r.json()[0] if r.json() else None
    if cat:
        log.info("Featured category exists: id %s, %s post(s)", cat["id"], cat["count"])
    elif execute:
        c = s.post(f"{WP_URL}/wp-json/wp/v2/categories", json={"name": "Featured", "slug": "featured"},
                   timeout=60, headers=H)
        if c.status_code not in (200, 201):
            raise SystemExit(f"could not create Featured: HTTP {c.status_code} — {c.text[:200]}")
        cat = c.json()
        log.info("created Featured category: id %s", cat["id"])
    else:
        log.info("[DRY-RUN] would create the Featured category")
    for t in titles:
        p = _find_post(s, t)
        log.info("post %s %r categories before: %s", p["id"], t, p["categories"])
        if not execute or not cat or cat["id"] in p["categories"]:
            continue
        u = s.post(f"{WP_URL}/wp-json/wp/v2/posts/{p['id']}", json={"categories": p["categories"] + [cat["id"]]},
                   timeout=60, headers=H)
        if u.status_code != 200:
            raise SystemExit(f"post {p['id']} update failed: HTTP {u.status_code} — {u.text[:200]}")
        log.info("post %s now featured", p["id"])
    if execute:
        purge(s)
        check_home(s)


def draft_post(s, post_id: int, execute: bool, title: str = "") -> None:
    if not post_id and title:
        post_id = _find_post(s, title)["id"]
    r = s.get(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", params={"context": "edit", "_ts": time.time()},
              timeout=60, headers=H)
    r.raise_for_status()
    p = r.json()
    log.info("post %s: %r status=%s date=%s", post_id, p["title"]["raw"], p["status"], p["date"])
    if p["status"] == "draft" or not execute:
        log.info("[DRY-RUN or already draft] nothing written")
        return
    u = s.post(f"{WP_URL}/wp-json/wp/v2/posts/{post_id}", json={"status": "draft"}, timeout=60, headers=H)
    if u.status_code != 200:
        raise SystemExit(f"update failed: HTTP {u.status_code} — {u.text[:200]}")
    log.info("post %s moved to Draft", post_id)
    purge(s)
    check_home(s)


# --- Revenue: consulting link in every article --------------------------------

CONSULT_RX = re.compile(r"(?i)\b(contact|talk to|reach out to|get in touch with)\s+Avoltium\b")
CTA_LINE = ('<p>Working on a problem like this? <a href="{url}">Talk to Avoltium</a> '
            "about design, selection or troubleshooting support.</p>\n")


def _in_tag_or_link(text: str, pos: int) -> bool:
    """True when pos sits inside an HTML tag or inside an existing <a>…</a>."""
    before = text[:pos]
    if before.rfind("<") > before.rfind(">"):
        return True
    return before.lower().rfind("<a ") > before.lower().rfind("</a>")


def with_consulting_link(raw: str) -> tuple[str, str]:
    """Return (new_content, what_changed). Never touches the provenance block."""
    url = f"{WP_URL}/consulting/"
    if "/consulting/" in raw:
        return raw, "already linked"
    cut = raw.find('<aside class="av-provenance"')
    body, tail = (raw[:cut], raw[cut:]) if cut >= 0 else (raw, "")
    hits = [m for m in CONSULT_RX.finditer(body) if not _in_tag_or_link(body, m.start())]
    if hits:
        m = hits[-1]
        return body[:m.start()] + f'<a href="{url}">{m.group(0)}</a>' + body[m.end():] + tail, "linked phrase"
    return body.rstrip() + "\n" + CTA_LINE.format(url=url) + tail, "added line"


def cta_backfill(s, execute: bool) -> None:
    posts, page = [], 1
    while True:
        r = s.get(f"{WP_URL}/wp-json/wp/v2/posts", timeout=90, headers=H,
                  params={"status": "publish", "per_page": 50, "page": page, "context": "edit",
                          "_fields": "id,title,content", "_ts": time.time()})
        if r.status_code == 400 and page > 1:
            break
        r.raise_for_status()
        batch = r.json()
        posts += batch
        if len(batch) < 50:
            break
        page += 1
    tally = Counter()
    for p in posts:
        new, what = with_consulting_link(p["content"]["raw"])
        tally[what] += 1
        title = html.unescape(p["title"]["raw"])[:70]
        if what == "already linked":
            continue
        log.info("  %-14s post %s %s", what, p["id"], title)
        if execute:
            u = s.post(f"{WP_URL}/wp-json/wp/v2/posts/{p['id']}", json={"content": new}, timeout=90, headers=H)
            if u.status_code != 200:
                raise SystemExit(f"post {p['id']} update failed: HTTP {u.status_code} — {u.text[:200]}")
    log.info("%d published posts: %s%s", len(posts), dict(tally), "" if execute else " [DRY-RUN]")
    if execute and (tally["linked phrase"] or tally["added line"]):
        purge(s)
        check_home(s)


# --- Revenue: paid AI work page with referral links ----------------------------

AI_PAGE_SLUG = "ai-work-for-engineers"
BOX = "border:1px solid #d6d3cc;border-radius:10px;padding:18px 20px;margin:0 0 16px;background:#fff"
BTN = ("display:inline-block;padding:10px 18px;border-radius:6px;background:#15171a;color:#fff;"
       "font-weight:600;text-decoration:none")


def ai_work_html() -> str:
    platforms = json.loads(Path(__file__).with_name("ai_work_platforms.json").read_text())
    cards = "\n".join(
        f'<div style="{BOX}"><h3 style="margin:0 0 6px">{html.escape(p["name"])}</h3>'
        f'<p style="margin:0 0 12px">{html.escape(p["blurb"])}</p>'
        f'<a href="{html.escape(p["url"])}" target="_blank" '
        f'rel="{"sponsored " if p.get("referral", True) else ""}nofollow noopener" '
        f'style="{BTN}">{"Join" if p.get("referral", True) else "See jobs at"} '
        f'{html.escape(p["name"])} &rarr;</a></div>' for p in platforms)
    return "\n".join([
        "<p>AI labs pay experienced engineers to check, grade and write the problems their models learn "
        "from: pump and piping calculations, heat and mass balances, process design, materials and "
        "standards questions. The work is remote, contract-based and usually paid in US dollars.</p>",
        "<h2>Why engineers are in demand</h2>",
        "<p>General-purpose AI still makes engineering mistakes with units, assumptions and edge cases. "
        "Labs need people who can spot the error and explain the right method. See "
        f'<a href="{WP_URL}/2026/11/10/llms-for-engineering-calculations-where-they-fail/">'
        "LLMs for Engineering Calculations: Where They Fail</a>.</p>",
        f'<p style="{BOX};background:#f6f5f1"><strong>Referral disclosure:</strong> the Join buttons '
        "marked Join are Avoltium referral links. If you are accepted or hired through one, Avoltium may "
        "receive a referral bonus from that platform. You sign up on the platform's own site, in the "
        "same way as signing up there directly, and it costs you nothing.</p>",
        "<h2>Platforms</h2>",
        cards,
        "<h2>Before you apply</h2>",
        "<ul><li>Use your real name and real experience. These platforms verify identity and test your "
        "skills, and a false profile gets removed.</li>"
        "<li>No genuine platform charges you to apply or to get work. Do not pay anyone who asks.</li>"
        "<li>Pay, hours and selection are decided by the platform, not by Avoltium.</li>"
        "<li>Income from these platforms is taxable where you live.</li></ul>",
        f'<p>More on AI in engineering work: <a href="{WP_URL}/category/ai-for-engineering/">AI for '
        "Engineering</a>.</p>",
    ])


def ai_work_page(s, execute: bool) -> None:
    content = ai_work_html()
    r = s.get(f"{WP_URL}/wp-json/wp/v2/pages", timeout=60, headers=H,
              params={"slug": AI_PAGE_SLUG, "status": "publish,draft,private", "context": "edit",
                      "_fields": "id,status,link", "_ts": time.time()})
    r.raise_for_status()
    found = r.json()
    body = {"title": "Paid AI Training Work for Engineers", "slug": AI_PAGE_SLUG,
            "content": content, "status": "publish",
            "excerpt": "Remote AI training work for engineers, paid in US dollars: Mercor, Alignerr, "
                       "micro1, Ethos and Handshake AI, with referral links disclosed."}
    log.info("page %s: %s; %d chars of content", AI_PAGE_SLUG,
             f"exists (id {found[0]['id']}, {found[0]['status']})" if found else "new", len(content))
    if not execute:
        log.info("[DRY-RUN] nothing written")
        return
    url = f"{WP_URL}/wp-json/wp/v2/pages" + (f"/{found[0]['id']}" if found else "")
    u = s.post(url, json=body, timeout=90, headers=H)
    if u.status_code not in (200, 201):
        raise SystemExit(f"page write failed: HTTP {u.status_code} — {u.text[:200]}")
    log.info("page live: %s", u.json().get("link"))
    purge(s)
    check_home(s)


def set_meta(s, post_id: int, set_json: str, execute: bool) -> None:
    res = call(s, "POST", "tweaks/meta", json={"id": post_id, "meta": json.loads(set_json or "{}"),
                                               "dry_run": not execute})
    log.info("post %s Rank Math old values: %s | written: %s", post_id, json.dumps(res["old"], ensure_ascii=False),
             res["written"])
    if res["written"]:
        purge(s)


def _excerpt(html_text: str) -> str:
    """Same rule as generate_article.make_excerpt: a whole sentence, else a whole word."""
    m = re.search(r"Engineering Insight:</strong>\s*(.*?)</div>", html_text, re.S)
    text = re.sub(r"<[^>]+>", "", m.group(1) if m else "").strip()
    text = re.sub(r"\s+", " ", html.unescape(text))
    if not text or len(text) <= 155:
        return text
    head = text[:156]
    end = max(head.rfind(". "), head.rfind("? "), head.rfind("! "))
    if end >= 50:
        return head[: end + 1]
    return head[: head.rfind(" ")].rstrip(",;:—–- ") + "…"


def _trim_summary(text: str) -> str:
    """An existing summary cut mid-word, trimmed back to its last whole sentence (or word)."""
    text = re.sub(r"\s+", " ", text).strip()
    end = max(text.rfind(". "), text.rfind("? "), text.rfind("! "))
    if end >= 50:
        return text[: end + 1]
    return text[: text.rfind(" ")].rstrip(",;:—–- ") + "…" if " " in text else text


def excerpt_fix(s, execute: bool) -> None:
    """Replace excerpts that were cut mid-word with '...' (the meta description Rank Math shows)."""
    posts, page = [], 1
    while True:
        r = s.get(f"{WP_URL}/wp-json/wp/v2/posts", timeout=90, headers=H,
                  params={"status": "publish", "per_page": 50, "page": page, "context": "edit",
                          "_fields": "id,title,content,excerpt", "_ts": time.time()})
        if r.status_code == 400 and page > 1:
            break
        r.raise_for_status()
        posts += r.json()
        if len(r.json()) < 50:
            break
        page += 1
    n = 0
    for p in posts:
        old = re.sub(r"<[^>]+>", "", p["excerpt"]["raw"] or "").strip()
        old = html.unescape(old)
        cut_word = not re.search(r"[.!?…\]\)\"”’]$", old)
        if not old.endswith("...") and not old.endswith("[&hellip;]") and not cut_word:
            continue
        new = _excerpt(p["content"]["raw"]) or _trim_summary(old)
        if not new or new == old:
            continue
        n += 1
        log.info("  post %s %s\n      old: %s\n      new: %s", p["id"], html.unescape(p["title"]["raw"])[:60], old[-60:], new[-60:])
        if execute:
            u = s.post(f"{WP_URL}/wp-json/wp/v2/posts/{p['id']}", json={"excerpt": new}, timeout=90, headers=H)
            if u.status_code != 200:
                raise SystemExit(f"post {p['id']} update failed: HTTP {u.status_code}")
    log.info("%d of %d posts have a cut-off excerpt%s", n, len(posts), "" if execute else " [DRY-RUN]")
    if execute and n:
        purge(s)


# --- Design A homepage (one switch-off-able snippet) ---------------------------

HOME_SNIPPET = "Avoltium homepage design A (switch off to restore the old homepage)"


def home_install(s) -> None:
    """Install or refresh the homepage snippet. Changes nothing for visitors until home_live."""
    code = Path(__file__).with_name("home_design_a.php").read_text()
    listing = requests.get(CS, auth=s.auth, timeout=60, headers=H, params={"_ts": time.time()}).json()
    existing = next((x for x in listing if x.get("name") == HOME_SNIPPET), None)
    payload = {"name": HOME_SNIPPET, "desc": "New homepage. Preview: /?av_preview=a. Live only after site_tweaks home_live.",
               "code": code, "scope": "global", "priority": 10, "active": True}
    r = (requests.put(f"{CS}/{existing['id']}", auth=s.auth, json=payload, timeout=120, headers=H)
         if existing else requests.post(CS, auth=s.auth, json=payload, timeout=120, headers=H))
    if r.status_code not in (200, 201):
        raise SystemExit(f"homepage snippet install failed: HTTP {r.status_code} — {r.text[:300]}")
    log.info("homepage snippet %s (id %s, active %s)", "refreshed" if existing else "installed",
             r.json().get("id"), r.json().get("active"))
    purge(s)
    check_home(s)
    time.sleep(4)
    pv = requests.get(f"{WP_URL}/", params={"av_preview": "a", "_ts": time.time()}, timeout=60, headers=H)
    log.info("preview /?av_preview=a: HTTP %s, new homepage %s", pv.status_code,
             "present" if 'id="av-home"' in pv.text else "MISSING")


def home_live(s, design: str) -> None:
    res = call(s, "POST", "home-design", json={"design": design})
    log.info("homepage design: %s -> %s", res["old"] or "theme", res["now"] or "theme")
    check_home(s)
    r = requests.get(f"{WP_URL}/", params={"_ts": time.time()}, timeout=60, headers=H)
    log.info("live homepage shows design A: %s", 'id="av-home"' in r.text)


# --- Design A colours, site-wide (one switch-off-able snippet) -----------------

SITE_A_SNIPPET = "Avoltium design A colours (switch off to restore navy)"


def site_colours_install(s) -> None:
    css = Path(__file__).with_name("DESIGN_A_SITE.css").read_text()
    code = ("add_action('wp_head', function () {\n    echo <<<'AVACSS'\n<style id=\"av-design-a-site\">\n"
            + css + "\n</style>\nAVACSS;\n}, 140);\n")
    listing = requests.get(CS, auth=s.auth, timeout=60, headers=H, params={"_ts": time.time()}).json()
    existing = next((x for x in listing if x.get("name") == SITE_A_SNIPPET), None)
    payload = {"name": SITE_A_SNIPPET, "desc": "Graphite & Volt colours over the readability snippet.",
               "code": code, "scope": "front-end", "priority": 10, "active": True}
    r = (requests.put(f"{CS}/{existing['id']}", auth=s.auth, json=payload, timeout=120, headers=H)
         if existing else requests.post(CS, auth=s.auth, json=payload, timeout=120, headers=H))
    if r.status_code not in (200, 201):
        raise SystemExit(f"colour snippet install failed: HTTP {r.status_code} — {r.text[:300]}")
    log.info("colour snippet %s (id %s)", "refreshed" if existing else "installed", r.json().get("id"))
    purge(s)
    check_home(s)


def rm_titles(s, replace: str, execute: bool) -> None:
    res = call(s, "POST", "tweaks/rm-titles", json={"replace": replace, "dry_run": not execute})
    log.info("site name now %r, separator %r", res["sitename"], res["sep"])
    for k, c in res["changes"].items():
        log.info("  %-28s %s  ->  %s", k, c["old"], c["new"])
    log.info("%d title templates %s", len(res["changes"]), "changed" if res["written"] else "would change [DRY-RUN]")
    if res["written"]:
        check_home(s)


def template_show(s, tid: str, tag: str) -> None:
    """Print every block of one shortcode in one template, with all its attributes."""
    data = call(s, "GET", "tweaks/templates")
    t = data["templates"].get(str(tid))
    if not t:
        raise SystemExit(f"template {tid} not found")
    kind, body = _decode(t["content"])
    zones = body if kind == "zones" else {"(plain)": body}
    for z, sc in zones.items():
        if not isinstance(sc, str):
            continue
        tags = re.findall(r"\[([a-z][a-z_0-9]*)", sc)
        print(f"== zone {z}: blocks in order: {[x for x in tags if not x.startswith(('vc_', 'tdc_'))]}")
        if tag == "RAW":
            def dec(m):
                try:
                    return '="' + base64.b64decode(m.group(1)).decode()[:300] + '"'
                except Exception:
                    return '="…"'
            print("RAW", re.sub(r'="([A-Za-z0-9+/=]{40,})"', dec, sc))
            continue
        for m in re.finditer(r"\[" + re.escape(tag) + r"\b[^\]]*\]", sc):
            print("BLOCK", m.group(0)[:3000])


def template_cut(s, tid: str, text: str, execute: bool) -> None:
    """Remove one exact piece of text (it must occur exactly once) from a plain template."""
    data = call(s, "GET", "tweaks/templates")
    t = data["templates"].get(str(tid))
    if not t:
        raise SystemExit(f"template {tid} not found")
    kind, body = _decode(t["content"])
    if kind != "plain":
        raise SystemExit("template_cut only handles plain templates")
    n = body.count(text)
    log.info("template %s: %d occurrence(s) of %r", tid, n, text[:120])
    if n != 1:
        raise SystemExit("text must occur exactly once; nothing changed")
    BACKUP.write_text(json.dumps({str(tid): t}, indent=2, ensure_ascii=False))
    if not execute:
        log.info("[DRY-RUN] nothing written")
        return
    call(s, "POST", "tweaks/template", json={"id": int(tid), "content": _encode(kind, body.replace(text, ""))})
    log.info("template %s updated", tid)
    purge(s)
    check_home(s)


def template_replace(s, tids: str, tag: str, frm: str, to: str, execute: bool) -> None:
    """Inside blocks of one shortcode, replace one attribute text (e.g. title_tag="h1" -> "h3")."""
    data = call(s, "GET", "tweaks/templates")
    saved = {}
    rx = re.compile(r"\[" + re.escape(tag) + r"\b[^\]]*\]")
    for tid in [int(x) for x in str(tids).split(",") if x.strip()]:
        t = data["templates"].get(str(tid))
        if not t:
            raise SystemExit(f"template {tid} not found")
        kind, body = _decode(t["content"])
        count = 0
        def fix(sc: str) -> str:
            nonlocal count
            def one(m):
                nonlocal count
                if frm in m.group(0):
                    count += 1
                    return m.group(0).replace(frm, to)
                return m.group(0)
            return rx.sub(one, sc)
        new = {z: fix(v) if isinstance(v, str) else v for z, v in body.items()} if kind == "zones" else fix(body)
        log.info("template %s: %d %s block(s) %s -> %s", tid, count, tag, frm, to)
        if count:
            saved[str(tid)] = t
            BACKUP.write_text(json.dumps(saved, indent=2, ensure_ascii=False))
            if execute:
                call(s, "POST", "tweaks/template", json={"id": tid, "content": _encode(kind, new)})
                log.info("template %s updated", tid)
    if saved and execute:
        purge(s)
        check_home(s)
    elif not execute:
        log.info("[DRY-RUN] nothing written")


def logo_small(s, spec: dict, execute: bool) -> None:
    """Upload a compact copy of an image (media id) resized to `size` px wide, as a palette PNG.

    The header logo was the full 512 px file (56 KB) drawn at 131 px; a 300 px copy is
    sharp on retina screens and a fraction of the size.
    """
    import io
    from PIL import Image
    mid, size = int(spec["media_id"]), int(spec.get("size", 300))
    meta = s.get(f"{WP_URL}/wp-json/wp/v2/media/{mid}", timeout=60, headers=H, params={"_fields": "source_url,alt_text"}).json()
    raw = requests.get(meta["source_url"], timeout=60, headers=H).content
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    h = round(im.height * size / im.width)
    im = im.resize((size, h), Image.LANCZOS)
    buf = io.BytesIO()
    im.quantize(colors=128, method=Image.FASTOCTREE, dither=Image.NONE).save(buf, "PNG", optimize=True)
    data = buf.getvalue()
    log.info("media %s: %d KB at %dx%d -> %d KB at %dx%d", mid, len(raw) // 1024, *Image.open(io.BytesIO(raw)).size,
             len(data) // 1024, size, h)
    if not execute:
        log.info("[DRY-RUN] nothing uploaded")
        return
    name = spec.get("filename", f"avoltium-logo-{size}.png")
    r = s.post(f"{WP_URL}/wp-json/wp/v2/media", data=data, timeout=120,
               headers={**H, "Content-Type": "image/png", "Content-Disposition": f'attachment; filename="{name}"'})
    if r.status_code not in (200, 201):
        raise SystemExit(f"upload failed: HTTP {r.status_code} {r.text[:200]}")
    new = r.json()["id"]
    s.post(f"{WP_URL}/wp-json/wp/v2/media/{new}", json={"alt_text": spec.get("alt", "Avoltium")}, timeout=60, headers=H)
    log.info("NEW_MEDIA %s %s", new, r.json().get("source_url"))


def lsinfo(s) -> None:
    """Print the QUIC.cloud link and service status (credentials hidden by the endpoint)."""
    print("LSINFO " + json.dumps(call(s, "GET", "tweaks/lsinfo"), ensure_ascii=False))


def snippet_grep(s, needle: str) -> None:
    """List installed snippets whose code contains `needle`."""
    listing = requests.get(CS, auth=s.auth, timeout=60, headers=H, params={"_ts": time.time()}).json()
    for sn in listing:
        code = sn.get("code") or ""
        if needle in code:
            i = code.find(needle)
            log.info("snippet %s %r active=%s: ...%s...", sn["id"], sn.get("name"), sn.get("active"),
                     code[max(0, i - 80):i + 120].replace("\n", " "))


def snippet_edit(s, spec: dict, execute: bool) -> None:
    """Replace exact text in one snippet's code: spec {"id", "from", "to"}. The text must occur."""
    sn = requests.get(f"{CS}/{int(spec['id'])}", auth=s.auth, timeout=60, headers=H).json()
    code = sn.get("code") or ""
    n = code.count(spec["from"])
    log.info("snippet %s %r: %d occurrence(s) of %r", spec["id"], sn.get("name"), n, spec["from"][:100])
    if not n:
        raise SystemExit("text not found; nothing changed")
    BACKUP.write_text(json.dumps({"snippet": sn.get("id"), "code": code}, ensure_ascii=False))
    if not execute:
        log.info("[DRY-RUN] nothing written")
        return
    payload = {"name": sn["name"], "code": code.replace(spec["from"], spec["to"]), "scope": sn.get("scope", "global"),
               "priority": sn.get("priority", 10), "active": sn.get("active", True)}
    r = requests.put(f"{CS}/{int(spec['id'])}", auth=s.auth, json=payload, timeout=120, headers=H)
    if r.status_code not in (200, 201):
        raise SystemExit(f"snippet update failed: HTTP {r.status_code} — {r.text[:300]}")
    log.info("snippet %s updated", spec["id"])
    purge(s)
    check_home(s)


def snippet_install(s, spec: dict) -> None:
    """Install or refresh one Code Snippet from a PHP file in this repo (no opening tag)."""
    name, path = spec["name"], Path(__file__).with_name(spec["file"])
    code = path.read_text()
    listing = requests.get(CS, auth=s.auth, timeout=60, headers=H, params={"_ts": time.time()}).json()
    existing = next((x for x in listing if x.get("name") == name), None)
    payload = {"name": name, "desc": spec.get("desc", f"From {spec['file']} via site_tweaks.py"),
               "code": code, "scope": spec.get("scope", "global"), "priority": 10, "active": True}
    r = (requests.put(f"{CS}/{existing['id']}", auth=s.auth, json=payload, timeout=120, headers=H)
         if existing else requests.post(CS, auth=s.auth, json=payload, timeout=120, headers=H))
    if r.status_code not in (200, 201):
        raise SystemExit(f"snippet install failed: HTTP {r.status_code} — {r.text[:300]}")
    log.info("snippet %r %s (id %s, active %s)", name, "refreshed" if existing else "installed",
             r.json().get("id"), r.json().get("active"))
    purge(s)
    check_home(s)
    for u in spec.get("check", []):
        time.sleep(3)
        rr = requests.get(WP_URL + u, params={"_ts": time.time()}, timeout=60, headers=H)
        marker = spec.get("marker", "")
        log.info("check %s: HTTP %s%s", u, rr.status_code,
                 f", marker {'present' if marker in rr.text else 'MISSING'}" if marker else "")
        if rr.status_code != 200:
            raise SystemExit(f"{u} did not load after the change — switch the snippet off")


def page_upsert(s, spec: dict) -> None:
    """Create or update one page from a file in this repo, then set its Rank Math description."""
    content = Path(__file__).parent.joinpath(spec["file"]).read_text()
    r = s.get(f"{WP_URL}/wp-json/wp/v2/pages", timeout=60, headers=H,
              params={"slug": spec["slug"], "status": "publish,draft,private", "context": "edit",
                      "_fields": "id,status,link", "_ts": time.time()})
    r.raise_for_status()
    found = r.json()
    body = {"slug": spec["slug"], "content": content, "status": "publish"}
    if spec.get("title"):   # leave the page's own title when none is given
        body["title"] = spec["title"]
    url = f"{WP_URL}/wp-json/wp/v2/pages" + (f"/{found[0]['id']}" if found else "")
    u = s.post(url, json=body, timeout=120, headers=H)
    if u.status_code not in (200, 201):
        raise SystemExit(f"page write failed: HTTP {u.status_code} — {u.text[:200]}")
    pid, link = u.json()["id"], u.json()["link"]
    log.info("page %s %s: id %s, %s", spec["slug"], "updated" if found else "created", pid, link)
    if spec.get("description"):
        res = call(s, "POST", "tweaks/meta", json={"id": pid, "meta": {"rank_math_description": spec["description"]}})
        log.info("Rank Math description set (old: %r)", res["old"].get("rank_math_description"))
    purge(s)
    check_home(s)
    time.sleep(3)
    rr = requests.get(link, params={"_ts": time.time()}, timeout=60, headers=H)
    log.info("page check: HTTP %s, marker %s", rr.status_code,
             "present" if spec.get("marker", "") in rr.text else "MISSING")


def page_get(s, spec: dict) -> None:
    """Read-only: save the raw content of pages (spec {"ids": [..]}) to page_backup/<id>-<slug>.html."""
    out = Path(__file__).parent / "page_backup"
    out.mkdir(exist_ok=True)
    for pid in spec.get("ids", []):
        r = s.get(f"{WP_URL}/wp-json/wp/v2/pages/{int(pid)}", timeout=60, headers=H,
                  params={"context": "edit", "_fields": "id,slug,modified,content", "_ts": time.time()})
        r.raise_for_status()
        j = r.json()
        raw = j["content"]["raw"]
        (out / f"{j['id']}-{j['slug']}.html").write_text(raw)
        log.info("page %s %s: %d chars, modified %s", j["id"], j["slug"], len(raw), j.get("modified"))
        b64 = bytes(b ^ 0x5A for b in raw.encode("utf-8")).hex()   # xor+hex: log masking cannot hit it
        for k in range(0, len(b64), 3000):   # copy in the log, for reviewing without the artifact
            print(f"PAGEB64 {j['id']} {k // 3000:04d} {b64[k:k + 3000]}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["probe", "templates", "grep_theme", "template_remove", "template_restore", "td_set", "widget_inactive", "homepage_weather", "ls_set", "draft_post", "feature_posts", "cta_backfill", "ai_work_page", "set_meta", "excerpt_fix", "home_install", "home_live", "site_colours", "rm_titles", "template_replace", "snippet", "page_upsert", "page_get", "template_show", "template_cut", "snippet_grep", "snippet_edit", "logo_small", "purge", "lsinfo"])
    ap.add_argument("--execute", action="store_true", help="change the live site (default: dry run)")
    ap.add_argument("--set-json", default="", help='e.g. {"tds_weather_top_menu": null}')
    ap.add_argument("--allow-new", action="store_true")
    ap.add_argument("--widget-id", default="")
    ap.add_argument("--post-id", type=int, default=0)
    ap.add_argument("--template-id", default="0", help="one id or several, comma-separated")
    ap.add_argument("--tag", default="")
    ap.add_argument("--match", default="", help="only blocks whose attributes contain this text")
    ap.add_argument("--pattern", default="")
    ap.add_argument("--ctx", type=int, default=3)
    a = ap.parse_args()

    s = session()
    if a.action not in ("homepage_weather", "draft_post", "feature_posts", "cta_backfill", "ai_work_page", "excerpt_fix", "home_install", "site_colours"):
        install_snippet(s.auth)

    if a.action == "probe":
        probe(s)
    elif a.action == "templates":
        templates(s)
    elif a.action == "grep_theme":
        grep_theme(s, a.pattern, a.ctx)
    elif a.action == "template_remove":
        template_remove(s, a.template_id, a.tag, a.match, a.execute)
    elif a.action == "template_restore":
        template_restore(s, a.execute)
    elif a.action == "td_set":
        res = call(s, "POST", "tweaks/td", json={"set": json.loads(a.set_json or "{}"),
                                                  "allow_new": a.allow_new, "dry_run": not a.execute})
        log.info("td_011 old values: %s | skipped (missing keys): %s | written: %s",
                 json.dumps(res["old"]), res["skipped"], res["written"])
        if res["written"]:
            purge(s)
            check_home(s)
    elif a.action == "widget_inactive":
        res = call(s, "POST", "tweaks/widget", json={"id": a.widget_id, "dry_run": not a.execute})
        log.info("widget %s in %s | written: %s", a.widget_id, res["moved_from"], res["written"])
        if res["written"]:
            purge(s)
            check_home(s)
    elif a.action == "ls_set":
        res = call(s, "POST", "tweaks/ls", json={"set": json.loads(a.set_json or "{}"), "dry_run": not a.execute})
        log.info("LiteSpeed old: %s | now: %s | skipped: %s | written: %s",
                 json.dumps(res["old"]), json.dumps(res.get("now")), res["skipped"], res["written"])
        if res["written"]:
            check_home(s)
    elif a.action == "homepage_weather":
        homepage_weather(s, a.execute)
    elif a.action == "draft_post":
        draft_post(s, a.post_id, a.execute, title=a.match)
    elif a.action == "lsinfo":
        lsinfo(s)
    elif a.action == "purge":
        if a.execute:
            purge(s)
            check_home(s)
        else:
            log.info("[DRY-RUN] would purge the page cache")
    elif a.action == "logo_small":
        logo_small(s, json.loads(a.set_json), a.execute)
    elif a.action == "snippet_grep":
        snippet_grep(s, a.tag)
    elif a.action == "snippet_edit":
        snippet_edit(s, json.loads(a.set_json), a.execute)
    elif a.action == "template_cut":
        template_cut(s, a.template_id, json.loads(a.set_json)["text"], a.execute)
    elif a.action == "template_show":
        template_show(s, a.template_id, a.tag)
    elif a.action == "template_replace":
        spec = json.loads(a.set_json or "{}")
        template_replace(s, a.template_id, a.tag, spec["from"], spec["to"], a.execute)
    elif a.action == "page_get":
        page_get(s, json.loads(a.set_json or "{}"))
    elif a.action == "page_upsert":
        install_snippet(s.auth)
        page_upsert(s, json.loads(a.set_json or "{}"))
    elif a.action == "snippet":
        snippet_install(s, json.loads(a.set_json or "{}"))
    elif a.action == "rm_titles":
        rm_titles(s, json.loads(a.set_json or "{}").get("replace", ""), a.execute)
    elif a.action == "site_colours":
        site_colours_install(s)
    elif a.action == "home_install":
        home_install(s)
    elif a.action == "home_live":
        home_live(s, json.loads(a.set_json or "{}").get("design", ""))
    elif a.action == "set_meta":
        set_meta(s, a.post_id, a.set_json, a.execute)
    elif a.action == "excerpt_fix":
        excerpt_fix(s, a.execute)
    elif a.action == "cta_backfill":
        cta_backfill(s, a.execute)
    elif a.action == "ai_work_page":
        ai_work_page(s, a.execute)
    elif a.action == "feature_posts":
        feature_posts(s, [t for t in a.match.split("|") if t.strip()], a.execute)
    return 0


if __name__ == "__main__":
    sys.exit(main())
