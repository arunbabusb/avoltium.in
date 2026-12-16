"""Build the 'first-screen styles' snippet from out/critical.json."""
import json
NAME = "Avoltium speed fix: first-screen styles inline"
TPL = r"""
// Avoltium speed fix (Dec 2026): the style rules the pages use go inline in <head>, in the same place
// as each theme stylesheet, and the full stylesheets load without holding up the first paint.
// The full files still load and sit where they were, so the finished page looks the same.
// Built by tools/speed95/critical.py from real page loads. Undo: switch this snippet off, then purge.
add_action('template_redirect', function () {
    if (is_admin() || wp_doing_ajax() || is_feed() || is_user_logged_in() || (defined('REST_REQUEST') && REST_REQUEST)) { return; }
    if (!(__LIVE__ || (isset($_GET['avfix']) && $_GET['avfix'] === '1'))) { return; }
    ob_start(function ($html) {
        if (stripos($html, '<html') === false) { return $html; }
        $end = stripos($html, '</head>');
        if ($end === false) { return $html; }
        $crit = array(
__ENTRIES__
        );
        // Google Fonts stylesheets: their @font-face rules go inline (fetched once a week), and the Latin
        // font files start loading at once, so the fonts are ready by the earlier first paint.
        $gf = function ($url) {
            $url = html_entity_decode($url);
            $k = 'av_gf_' . md5($url);
            $css = get_transient($k);
            if ($css === false) {
                $r = wp_remote_get($url, array('timeout' => 4, 'user-agent' => 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'));
                $css = (!is_wp_error($r) && (int) wp_remote_retrieve_response_code($r) === 200) ? (string) wp_remote_retrieve_body($r) : '';
                if (strpos($css, '@font-face') === false || strpos($css, '<') !== false) { $css = ''; }
                set_transient($k, $css, $css !== '' ? WEEK_IN_SECONDS : HOUR_IN_SECONDS);
            }
            return $css;
        };
        $head = preg_replace_callback('#<link\b[^>]*>#i', function ($m) use ($crit, $gf) {
            $t = $m[0];
            if (preg_match('#\brel=(["\'])(stylesheet|preload)\1#i', $t) && preg_match('#\bhref=(["\'])(https://fonts\.googleapis\.com/css[^"\']*)\1#i', $t, $h)) {
                $css = $gf($h[2]);
                if ($css === '') { return $t; }
                $pre = '';
                if (stripos($h[2], 'display=optional') !== false && preg_match_all('#/\* latin \*/\s*@font-face\s*\{[^}]*?url\((https://fonts\.gstatic\.com/[^)\s]+\.woff2)\)#', $css, $u)) {
                    foreach (array_slice(array_unique($u[1]), 0, 3) as $f) { $pre .= '<link rel="preload" as="font" type="font/woff2" crossorigin href="' . esc_url($f) . '">'; }
                }
                $css = trim(preg_replace('#\s+#', ' ', preg_replace('#/\*.*?\*/#s', '', $css)));
                return $pre . '<style id="' . (preg_match('#\bid=(["\'])([^"\']+)\1#i', $t, $i2) ? esc_attr($i2[2]) : 'av-gf') . '-inline">' . $css . '</style>';
            }
            if (!preg_match('#\brel=(["\'])stylesheet\1#i', $t)) { return $t; }
            if (!preg_match('#\bid=(["\'])([^"\']+)\1#i', $t, $id) || !isset($crit[$id[2]])) { return $t; }
            if (preg_match('#\bmedia=(["\'])(?!all\1|screen\1)#i', $t)) { return $t; }
            $a = preg_replace('#\smedia=(["\'])[^"\']*\1#i', '', $t);
            $a = preg_replace('#\s*/?>$#', ' media="print" onload="this.media=\'all\'">', $a);
            return '<style id="' . $id[2] . '-first">' . $crit[$id[2]] . '</style>' . $a . '<noscript>' . $t . '</noscript>';
        }, substr($html, 0, $end));
        if (strpos($head, 'fonts.gstatic.com') !== false && stripos($head, 'preconnect" href="https://fonts.gstatic.com') === false) {
            $head = preg_replace('#<head\b[^>]*>#i', '$0<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>', $head, 1);
        }
        return $head . substr($html, $end);
    });
}, 0);
"""
def code(live, crit):
    ents = []
    for i, (lid, css) in enumerate(crit.items()):
        assert "'" not in lid and f'AVC{i}' not in css
        ents.append(f"            '{lid}' => <<<'AVC{i}'\n{css}\nAVC{i}\n            ,")
    return TPL.replace('__ENTRIES__', '\n'.join(ents)).replace('__LIVE__', 'true' if live else 'false').strip() + "\n"
