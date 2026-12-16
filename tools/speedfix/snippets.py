"""The Avoltium speed-fix snippets (Dec 16 2026). Each one does nothing for visitors while
LIVE is false, except on a page opened with ?avfix=1 (a preview that the look check uses)."""

FONTS = r"""
// Avoltium speed fix: skip the theme's old Google fonts (Merriweather Sans, Open Sans, Roboto).
// The site has used Inter and Manrope since the 2026 design, so this file only cost time.
// Undo: switch this snippet off.
add_action('wp_enqueue_scripts', function () {
    if (!(__LIVE__ || (isset($_GET['avfix']) && $_GET['avfix'] === '1'))) { return; }
    wp_dequeue_style('google-fonts-style');
    wp_deregister_style('google-fonts-style');
}, 1000);
add_action('wp_print_styles', function () {
    if (!(__LIVE__ || (isset($_GET['avfix']) && $_GET['avfix'] === '1'))) { return; }
    wp_dequeue_style('google-fonts-style');
}, 1000);
"""

ADS = r"""
// Avoltium speed fix: ads, consent and tracking scripts start on the visitor's first scroll, tap,
// key or mouse move, as on TechJobs360 (site_ops.py delay-3p). Their <script src> tags are
// rewritten to type="av/delay"; inline (adsbygoogle = ...).push({}) calls only queue, so nothing is lost.
// Undo: switch this snippet off, then purge the cache.
add_action('template_redirect', function () {
    if (is_admin() || wp_doing_ajax() || is_feed() || (defined('REST_REQUEST') && REST_REQUEST)) { return; }
    if (!(__LIVE__ || (isset($_GET['avfix']) && $_GET['avfix'] === '1'))) { return; }
    ob_start(function ($html) {
        if (stripos($html, '<html') === false) { return $html; }
        $hosts = '(?:pagead2\.googlesyndication\.com|googletagmanager\.com|fundingchoicesmessages\.google\.com|cdn\.webpushr\.com|webpushr\.com)';
        $html = preg_replace_callback('#<script\b([^>]*?)\bsrc=(["\'])(https?:)?//[^"\']*' . $hosts . '[^"\']*\2([^>]*)>#i', function ($m) {
            $tag = $m[0];
            if (stripos($tag, 'av/delay') !== false) { return $tag; }
            $tag = preg_replace('#\stype=(["\'])[^"\']*\1#i', '', $tag);
            $tag = preg_replace('#\bsrc=#i', 'data-av-src=', $tag, 1);
            return str_replace('<script', '<script type="av/delay"', $tag);
        }, $html);
        $loader = '<script>(function(){var d=false;function go(){if(d)return;d=true;'
            . 'document.querySelectorAll(\'script[type="av/delay"]\').forEach(function(o){var s=document.createElement("script");'
            . 'for(var i=0;i<o.attributes.length;i++){var a=o.attributes[i];if(a.name!=="type"&&a.name!=="data-av-src")s.setAttribute(a.name,a.value);}'
            . 's.src=o.getAttribute("data-av-src");s.async=true;o.parentNode.replaceChild(s,o);});}'
            . '["scroll","touchstart","pointerdown","keydown","mousemove","wheel"].forEach(function(e){addEventListener(e,go,{once:true,passive:true});});})();</script>';
        return preg_replace('#</body>#i', $loader . '</body>', $html, 1);
    });
}, 0);
"""

SNIPPETS = {
    'fonts': ("Avoltium speed fix: no old Google fonts", FONTS),
    'ads': ("Avoltium speed fix: ads start on first scroll or tap", ADS),
}
def code(key, live):
    return SNIPPETS[key][1].replace('__LIVE__', 'true' if live else 'false').strip() + "\n"
