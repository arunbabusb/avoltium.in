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
        $head = preg_replace_callback('#<link\b[^>]*>#i', function ($m) use ($crit) {
            $t = $m[0];
            if (!preg_match('#\brel=(["\'])stylesheet\1#i', $t)) { return $t; }
            if (!preg_match('#\bid=(["\'])([^"\']+)\1#i', $t, $id) || !isset($crit[$id[2]])) { return $t; }
            if (preg_match('#\bmedia=(["\'])(?!all\1|screen\1)#i', $t)) { return $t; }
            $a = preg_replace('#\smedia=(["\'])[^"\']*\1#i', '', $t);
            $a = preg_replace('#\s*/?>$#', ' media="print" onload="this.media=\'all\'">', $a);
            return '<style id="' . $id[2] . '-first">' . $crit[$id[2]] . '</style>' . $a . '<noscript>' . $t . '</noscript>';
        }, substr($html, 0, $end));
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
