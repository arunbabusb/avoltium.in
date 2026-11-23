/**
 * Avoltium design A on article pages ("Graphite & Volt").
 *
 * Adds an expert-call card after each article's Key points, a free-calculators
 * strip just above the author note, and Option A styling for the Engineering
 * Insight box, headings and tables. Installed by site_tweaks.py (action
 * snippet). Deactivate this snippet to return articles to how they were:
 * nothing in the posts themselves is changed.
 */
add_filter('the_content', function ($html) {
    if (!is_singular('post') || !in_the_loop() || !is_main_query()) { return $html; }
    if (strpos($html, 'av-a-call') !== false) { return $html; }
    $home = home_url('/');

    $call = '<aside class="av-a-call" aria-label="Expert call">'
          . '<p class="av-a-mono">EXPERT CALL · USD 500</p>'
          . '<p class="av-a-h">Working on a problem like this?</p>'
          . '<p>One hour with Arun Babu on your drawing, datasheet or failure. You leave with a clear next step.</p>'
          . '<a class="av-a-btn" href="' . esc_url($home . 'consulting/') . '">Book an expert call →</a></aside>';

    $tools = '<aside class="av-a-tools" aria-label="Free calculators"><p class="av-a-mono">FREE ENGINEERING CALCULATORS</p><div>'
           . '<a href="' . esc_url($home . 'lcoh-calculator/') . '">LCOH calculator</a>'
           . '<a href="' . esc_url($home . 'electrolyzer-calculator/') . '">Electrolyser calculator</a>'
           . '<a href="' . esc_url($home . 'water-consumption-treatment-calculator/') . '">Water consumption &amp; treatment</a>'
           . '<a href="' . esc_url($home . 'calculators/') . '">All calculators →</a></div></aside>';

    // 1. Expert-call card: after the Key points list, else after the third paragraph.
    $placed = false;
    $kp = stripos($html, '<strong>Key points</strong>');
    if ($kp !== false) {
        $end = stripos($html, '</ul>', $kp);
        if ($end !== false) {
            $end += 5;
            $html = substr($html, 0, $end) . "\n" . $call . substr($html, $end);
            $placed = true;
        }
    }
    if (!$placed) {
        $pos = 0;
        for ($i = 0; $i < 3 && $pos !== false; $i++) {
            $pos = stripos($html, '</p>', $pos ? $pos + 4 : 0);
        }
        if ($pos !== false) { $html = substr($html, 0, $pos + 4) . "\n" . $call . substr($html, $pos + 4); }
    }

    // 2. Calculators strip: above the author/provenance note, else at the end.
    $prov = strpos($html, '<aside class="av-provenance"');
    $html = $prov !== false ? substr($html, 0, $prov) . $tools . "\n" . substr($html, $prov) : $html . $tools;
    return $html;
}, 20);

add_action('wp_head', function () {
    if (!is_singular('post')) { return; }
    echo '<style id="av-design-a-articles">' . <<<'CSS'
.av-a-call p.av-a-mono,.av-a-tools p.av-a-mono,.td-post-content .av-a-call p.av-a-mono,.td-post-content .av-a-tools p.av-a-mono,.tdb_single_content .av-a-call p.av-a-mono,.tdb_single_content .av-a-tools p.av-a-mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace!important;font-size:12px!important;line-height:1.4!important;letter-spacing:.08em;margin:0 0 8px!important}
.td-post-content .av-a-call p.av-a-h,.tdb_single_content .av-a-call p.av-a-h{font-size:21px!important;line-height:1.25!important;font-weight:800!important}
.td-post-content .av-a-call p,.tdb_single_content .av-a-call p{font-size:16px!important;line-height:1.55!important}
.av-a-call{margin:28px 0;padding:22px 24px;border-radius:10px;background:#C8F04A;color:#15171A}
.av-a-call p{color:#15171A!important;margin:0 0 10px}
.av-a-call .av-a-h{font-family:"Manrope","Inter",sans-serif;font-weight:800;font-size:21px;line-height:1.25}
.td-post-content .av-a-call a.av-a-btn,.tdb_single_content .av-a-call a.av-a-btn{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:6px;background:#15171A;color:#F5F3EE!important;font-weight:700;text-decoration:none!important}
.td-post-content .av-a-call a.av-a-btn:hover,.tdb_single_content .av-a-call a.av-a-btn:hover{background:#2A2E33}
.av-a-tools{margin:32px 0 24px;padding:20px 22px;border-radius:10px;background:#15171A;color:#F5F3EE}
.av-a-tools .av-a-mono{color:#C8F04A!important}
.av-a-tools div{display:flex;flex-wrap:wrap;gap:10px}
.td-post-content .av-a-tools a,.tdb_single_content .av-a-tools a{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border:1px solid #4A5058;border-radius:6px;color:#F5F3EE!important;text-decoration:none!important;font-weight:600;font-size:15px}
.td-post-content .av-a-tools a:hover,.tdb_single_content .av-a-tools a:hover{border-color:#C8F04A;color:#C8F04A!important}
.td-post-content div[style*="#0056b3"],.tdb_single_content div[style*="#0056b3"]{border:1px solid #15171A!important;border-left:5px solid #15171A!important;border-radius:10px!important;background:#FFFFFF!important;padding:20px 22px!important}
.td-post-content h2,.tdb_single_content h2{color:#15171A!important;padding-bottom:8px;border-bottom:2px solid #E4E1D8}
.td-post-content table th,.tdb_single_content table th,.td-post-content table thead td,.tdb_single_content table thead td{background:#15171A!important;color:#F5F3EE!important}
.td-post-content table,.tdb_single_content table{border-collapse:collapse}
.td-post-content table td,.tdb_single_content table td{border-color:#DAD6CC!important}
CSS
    . "</style>\n";
}, 150);
