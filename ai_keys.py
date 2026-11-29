#!/usr/bin/env python3
"""Install the "AI Keys" admin page (Tools > AI Keys) as a Code Snippet.

Arun pastes his own free Gemini / OpenRouter / Groq keys there (never in chat)
and presses Test. Keys are stored in a WordPress option (not autoloaded), shown
masked, editable only by administrators, sent only to the provider's own API.
This stage only stores and tests keys; the article engine will read them later.
Undo: deactivate snippet "AI Keys page". Dry run by default.
"""
import argparse, os, sys, time
import requests

WP = (os.getenv("WP_URL") or os.getenv("TECHJOBS_WP_URL") or "").rstrip("/")
AUTH = (os.getenv("WP_USERNAME") or os.getenv("TECHJOBS_WP_USERNAME") or "",
        os.getenv("WP_APP_PASSWORD") or os.getenv("TECHJOBS_WP_APP_PASSWORD") or "")
UA = {"User-Agent": "AIKeys-deploy/1.0"}
NAME = "AI Keys page"
CODE = r"""
if (!function_exists('aik_providers')) {
function aik_providers() {
    return array(
        'gemini'     => array('Gemini (Google AI Studio)', 'https://aistudio.google.com/apikey'),
        'openrouter' => array('OpenRouter', 'https://openrouter.ai/keys'),
        'groq'       => array('Groq', 'https://console.groq.com/keys'),
        'pexels'     => array('Pexels (free photos)', 'https://www.pexels.com/api/new/'),
        'pixabay'    => array('Pixabay (free photos, optional)', 'https://pixabay.com/api/docs/'),
    );
}
function aik_get() { $k = get_option('ai_engine_keys', array()); return is_array($k) ? $k : array(); }
function aik_mask($v) { return $v ? str_repeat('•', 8) . substr($v, -4) : ''; }
function aik_test($p, $key) {
    if ($p === 'gemini') { $r = wp_remote_get('https://generativelanguage.googleapis.com/v1beta/models?pageSize=1', array('timeout' => 20, 'headers' => array('x-goog-api-key' => $key))); }
    elseif ($p === 'openrouter') { $r = wp_remote_get('https://openrouter.ai/api/v1/auth/key', array('timeout' => 20, 'headers' => array('Authorization' => 'Bearer ' . $key))); }
    elseif ($p === 'pexels') { $r = wp_remote_get('https://api.pexels.com/v1/search?query=office&per_page=1', array('timeout' => 20, 'headers' => array('Authorization' => $key))); }
    elseif ($p === 'pixabay') { $r = wp_remote_get('https://pixabay.com/api/?q=office&per_page=3&key=' . rawurlencode($key), array('timeout' => 20)); }
    else { $r = wp_remote_get('https://api.groq.com/openai/v1/models', array('timeout' => 20, 'headers' => array('Authorization' => 'Bearer ' . $key))); }
    if (is_wp_error($r)) { return 'No answer: ' . $r->get_error_message(); }
    $c = wp_remote_retrieve_response_code($r);
    return $c === 200 ? 'OK - key works' : 'Failed (HTTP ' . $c . ') - check the key';
}
add_action('admin_menu', function () {
    add_management_page('AI Keys', 'AI Keys', 'manage_options', 'ai-keys', 'aik_page');
});
function aik_page() {
    if (!current_user_can('manage_options')) { return; }
    $keys = aik_get(); $msg = array();
    if (!empty($_POST['aik_nonce']) && wp_verify_nonce($_POST['aik_nonce'], 'aik')) {
        foreach (aik_providers() as $p => $info) {
            $v = isset($_POST['k_' . $p]) ? trim(wp_unslash($_POST['k_' . $p])) : '';
            if ($v !== '' && strpos($v, '•') === false) { $keys[$p] = $v; $msg[$p] = 'Saved.'; }
            if (!empty($_POST['clear_' . $p])) { unset($keys[$p]); $msg[$p] = 'Removed.'; }
        }
        update_option('ai_engine_keys', $keys, false);
        if (!empty($_POST['aik_test'])) {
            $t = sanitize_key($_POST['aik_test']);
            if (isset($keys[$t])) { $msg[$t] = aik_test($t, $keys[$t]); } else { $msg[$t] = 'No key saved yet.'; }
        }
    }
    echo '<div class="wrap"><h1>AI Keys</h1><p>Paste your own free keys here. They stay on this site and are sent only to the provider. Press <b>Save</b>, then <b>Test</b>.</p>';
    echo '<form method="post">'; wp_nonce_field('aik', 'aik_nonce');
    echo '<table class="form-table">';
    foreach (aik_providers() as $p => $info) {
        $has = !empty($keys[$p]);
        echo '<tr><th>' . esc_html($info[0]) . '<br><a href="' . esc_url($info[1]) . '" target="_blank" rel="noopener" style="font-weight:400">get a free key</a></th><td>';
        echo '<input type="text" autocomplete="off" name="k_' . esc_attr($p) . '" value="' . esc_attr(aik_mask($has ? $keys[$p] : '')) . '" class="regular-text" placeholder="paste key here"> ';
        echo '<button class="button" name="aik_test" value="' . esc_attr($p) . '">Save and test</button> ';
        if ($has) { echo '<label><input type="checkbox" name="clear_' . esc_attr($p) . '" value="1"> remove</label>'; }
        if (!empty($msg[$p])) { echo '<p><strong>' . esc_html($msg[$p]) . '</strong></p>'; }
        echo '</td></tr>';
    }
    echo '</table><p><button class="button button-primary">Save</button></p></form></div>';
}
}
"""


def api(m, path, body=None):
    r = requests.request(m, f"{WP}/wp-json{path}", auth=AUTH, json=body, headers=UA, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"{m} {path}: HTTP {r.status_code} {r.text[:300]}")
    return r.json()


def ok():
    for _ in range(2):
        try:
            r = requests.get(WP + "/", headers=UA, timeout=90)
            if r.status_code == 200 and "</html>" in r.text.lower() and "critical error" not in r.text.lower():
                print(f"  home HTTP 200 {r.elapsed.total_seconds():.1f}s OK"); return True
        except requests.RequestException:
            pass
        time.sleep(15)
    print("  home PROBLEM"); return False


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--execute", action="store_true"); a = ap.parse_args()
    if not a.execute:
        print("Dry run:", len(CODE), "bytes"); return 0
    if not ok():
        return 1
    ex = next((s for s in (api("GET", "/code-snippets/v1/snippets") or []) if s.get("name") == NAME), None)
    body = {"name": NAME, "code": CODE, "scope": "admin", "active": True, "desc": "Admin page Tools > AI Keys."}
    s = api("POST", f"/code-snippets/v1/snippets/{ex['id']}" if ex else "/code-snippets/v1/snippets", body)
    if not s.get("active"):
        s = api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": True})
    print(f"{WP}: snippet #{s['id']} active={s.get('active')} err={str(s.get('code_error') or '')[:200]}")
    time.sleep(5)
    if not ok():
        api("POST", f"/code-snippets/v1/snippets/{s['id']}", {"active": False}); print("switched OFF"); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
