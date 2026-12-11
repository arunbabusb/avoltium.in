/**
 * Avoltium homepage, design A ("Graphite & Volt").
 *
 * Installed by site_tweaks.py (action home_install). Shows the new homepage
 * only when the option av_home_design is "a", or to anyone opening
 * /?av_preview=a for checking. Deactivate this snippet to get the theme's
 * own homepage back exactly as it was: nothing in the page itself is changed.
 */
add_action('rest_api_init', function () {
    register_rest_route('av/v1', '/home-design', [
        'methods' => 'POST',
        'permission_callback' => function () { return current_user_can('manage_options'); },
        'callback' => function ($req) {
            $old = get_option('av_home_design', '');
            $new = (string) ($req->get_json_params()['design'] ?? '');
            update_option('av_home_design', $new === 'a' ? 'a' : '');
            do_action('litespeed_purge_all');
            return ['old' => $old, 'now' => get_option('av_home_design', '')];
        },
    ]);
});

add_action('template_redirect', function () {
    if (!is_front_page()) { return; }
    $live = get_option('av_home_design') === 'a';
    $preview = isset($_GET['av_preview']) && $_GET['av_preview'] === 'a';
    if (!$live && !$preview) { return; }

    if ($preview && !$live) {
        add_action('wp_head', function () { echo "<meta name=\"robots\" content=\"noindex\">\n"; }, 1);
    }
    add_action('wp_enqueue_scripts', function () {
        wp_enqueue_style('av-a-fonts', 'https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@600;700&display=optional', [], null);
    }, 20);
    add_action('wp_head', function () {
        echo '<style id="av-home-a">' . <<<'CSS'
.av-a{--ink:#15171A;--ink2:#1B1E22;--line:#2F343A;--paper:#F5F3EE;--rule:#DAD6CC;--muted:#4A4F56;--soft:#B9BEC4;--volt:#C8F04A;
font-family:Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--paper);line-height:1.5}
.av-a *{box-sizing:border-box}
.av-a h1,.av-a h2,.av-a h3{font-family:"Space Grotesk",Inter,system-ui,sans-serif;margin:0;letter-spacing:-.015em;color:inherit}
.av-a p{margin:0}
.av-a a{text-decoration:none}
.av-a .w{max-width:1200px;margin:0 auto;padding:0 24px}
.av-a .mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13px;letter-spacing:.08em}
.av-a .dark{background:var(--ink);color:#F5F3EE}
.av-a .btn{display:inline-flex;align-items:center;gap:10px;min-height:52px;padding:0 24px;border-radius:6px;font-weight:600;font-size:16px}
.av-a .btn-volt{background:var(--volt);color:var(--ink)}
.av-a .btn-volt:hover{background:#B8E23A;color:var(--ink)}
.av-a .btn-line{border:1px solid #4A5058;color:#F5F3EE}
.av-a .btn-line:hover{border-color:#F5F3EE;color:#F5F3EE}
.av-a .hero{padding:72px 0 88px}
.av-a .hero-row{display:flex;flex-wrap:wrap;gap:56px;align-items:flex-start}
.av-a .hero-text{flex:1 1 560px;min-width:0}
.av-a .eyebrow{color:var(--volt);margin-bottom:22px}
.av-a .hero h1{font-weight:600;font-size:clamp(2.4rem,5.2vw,4.6rem);line-height:1.04;letter-spacing:-.02em}
.av-a .lede{margin-top:26px;max-width:600px;font-size:19px;line-height:1.6;color:var(--soft)}
.av-a .ctas{display:flex;flex-wrap:wrap;gap:14px;margin-top:34px}
.av-a .fine{margin-top:20px;color:#8D939A;font-size:13px;letter-spacing:0}
.av-a .sheet{flex:1 1 380px;min-width:0;border:1px solid var(--line);border-radius:10px;background:var(--ink2)}
.av-a .sheet-top,.av-a .sheet-foot{display:flex;justify-content:space-between;gap:12px;padding:15px 22px;color:#8D939A;font-size:12px}
.av-a .sheet-top{border-bottom:1px solid var(--line)}.av-a .sheet-foot{border-top:1px solid var(--line)}
.av-a dl{margin:0;padding:4px 22px 8px}
.av-a dl div{display:grid;grid-template-columns:120px minmax(0,1fr);gap:14px;padding:13px 0;border-bottom:1px dashed var(--line)}
.av-a dl div:last-child{border-bottom:0}
.av-a dt{color:var(--volt);font-size:12px;padding-top:3px;letter-spacing:.04em}
.av-a dd{margin:0;font-size:15px;color:#D9DCDF}
.av-a .strip{border-bottom:1px solid var(--rule);padding:26px 0}
.av-a .strip .w{display:flex;flex-wrap:wrap;align-items:center;gap:10px 34px}
.av-a .strip .mono{font-size:12px;color:#5A5F66}
.av-a .strip b{font-family:"Space Grotesk",Inter,sans-serif;font-weight:600;font-size:19px;color:#2A2E33}
.av-a .sec{padding:88px 0}
.av-a .sec-head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:20px;margin-bottom:40px}
.av-a .sec-head > div{flex:1 1 520px}
.av-a .kicker{color:#5A5F66;margin-bottom:12px}
.av-a .dark .kicker{color:var(--volt)}
.av-a h2{font-weight:600;font-size:clamp(1.9rem,3.4vw,3rem);line-height:1.1}
.av-a .sec-note{flex:1 1 320px;max-width:440px;font-size:17px;line-height:1.6;color:var(--muted)}
.av-a .grid{display:flex;flex-wrap:wrap;gap:20px}
.av-a .card{flex:1 1 320px;min-width:0;background:#fff;border:1px solid var(--rule);border-radius:10px;padding:26px;color:var(--ink)}
.av-a .card h3{font-weight:600;font-size:21px;margin:18px 0 8px}
.av-a .card p{font-size:16px;line-height:1.55;color:var(--muted)}
.av-a .card ul{margin:16px 0 0;padding-left:18px;font-size:15px;line-height:1.8;color:#2A2E33}
.av-a .card svg{display:block}
.av-a .step{flex:1 1 320px;min-width:0;padding:28px;border-radius:10px;background:#fff;border:1px solid var(--rule)}
.av-a .step.on{background:var(--ink);color:#F5F3EE;border-color:var(--ink)}
.av-a .step .mono{color:#5A5F66;margin-bottom:36px;display:block}.av-a .step.on .mono{color:var(--volt)}
.av-a .step h3{font-size:23px;font-weight:600;margin-bottom:10px}
.av-a .step p{font-size:16px;line-height:1.6;color:var(--muted)}.av-a .step.on p{color:var(--soft)}
.av-a .step .price{margin-top:18px;font-family:"Space Grotesk",Inter,sans-serif;font-weight:600;font-size:26px;color:inherit}
.av-a .step.on .price{color:#F5F3EE}
.av-a .tool{flex:1 1 320px;min-width:0;display:flex;flex-direction:column;gap:12px;padding:26px;border-radius:10px;border:1px solid var(--line);background:var(--ink2);color:#F5F3EE}
.av-a .tool:hover{border-color:var(--volt);color:#F5F3EE}
.av-a .tool .mono{font-size:12px;color:#8D939A;letter-spacing:.04em}
.av-a .tool b{font-family:"Space Grotesk",Inter,sans-serif;font-weight:600;font-size:23px}
.av-a .tool span.d{font-size:16px;line-height:1.55;color:var(--soft)}
.av-a .tool span.go{margin-top:auto;font-weight:600;color:var(--volt)}
.av-a .more{font-weight:600;font-size:16px;color:inherit;text-decoration:underline}
.av-a .dark .more{color:#F5F3EE}
.av-a .guide{flex:1 1 250px;min-width:0;display:flex;flex-direction:column;gap:12px;padding:22px;border-radius:10px;background:#fff;border:1px solid var(--rule);color:var(--ink)}
.av-a .guide:hover{border-color:var(--ink);color:var(--ink)}
.av-a .guide .gimg{display:block;margin:-22px -22px 4px;aspect-ratio:16/9;overflow:hidden;border-radius:10px 10px 0 0;background:#E5E7EB}
.av-a .guide .gimg img{width:100%;height:100%;object-fit:cover;display:block}
.av-a .guide{flex:1 1 300px}
.av-a .guide .gban{display:flex;align-items:center;justify-content:center}
.av-a .tag{align-self:flex-start;padding:4px 10px;border-radius:4px;background:var(--ink);color:#F5F3EE;font-size:11px;letter-spacing:.06em}
.av-a .guide b{font-family:"Space Grotesk",Inter,sans-serif;font-weight:600;font-size:19px;line-height:1.28}
.av-a .guide span.d{font-size:15px;line-height:1.55;color:var(--muted)}
.av-a .guide span.go{margin-top:auto;font-weight:600;font-size:15px}
.av-a .brief{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:22px;padding:34px;border-radius:10px;background:var(--volt);color:var(--ink)}
.av-a .brief > div{flex:1 1 520px;min-width:0}
.av-a .brief h2{font-size:28px;margin:8px 0}
.av-a .brief .btn{background:var(--ink);color:#F5F3EE}
.av-a .contact .w{display:flex;flex-wrap:wrap;gap:44px;align-items:flex-end;justify-content:space-between}
.av-a .contact h2{font-size:clamp(2.1rem,4.2vw,3.6rem);line-height:1.06;letter-spacing:-.02em;margin-bottom:18px}
.av-a .contact p.l{max-width:560px;font-size:18px;line-height:1.6;color:var(--soft)}
.av-a .contact .links{flex:0 1 360px;display:flex;flex-direction:column;gap:12px;width:100%}
.av-a .contact .btn{justify-content:space-between;min-height:56px;font-size:17px}
.av-a .av-lib{margin-top:22px;background:var(--ink);color:#F5F3EE;border-radius:10px;padding:28px;display:flex;flex-wrap:wrap;gap:20px;align-items:center;justify-content:space-between}
.av-a .av-lib-t{flex:1 1 520px;min-width:0}
.av-a .av-lib .mono{color:var(--volt);margin:0 0 10px}
.av-a .av-lib b{display:block;font-family:"Space Grotesk",Inter,system-ui,sans-serif;font-size:24px;line-height:1.2;font-weight:600}
.av-a .av-lib-t>span{display:block;margin-top:8px;color:var(--soft);font-size:15.5px}
.av-a .av-lib-c{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
.av-a .av-lib-c a{border:1px solid #4A5058;color:#F5F3EE;border-radius:999px;padding:6px 12px;font-size:13.5px}
.av-a .av-lib-c a:hover{border-color:var(--volt);color:var(--volt)}
@media (max-width:640px){.av-a .hero{padding:44px 0 60px}.av-a .sec{padding:60px 0}.av-a .brief{padding:24px}.av-a dl div{grid-template-columns:108px minmax(0,1fr)}.av-a dt{font-size:11px}}
CSS
        . "</style>\n";
    }, 99);

    $arrow = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';
    $home = home_url('/');
    $ico = function ($paths) { return '<svg viewBox="0 0 64 64" width="76" height="76" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' . $paths . '</svg>'; };
    $ban = function ($from, $to, $paths) use ($ico) { return '<span class="gimg gban" style="background:linear-gradient(135deg,' . $from . ',' . $to . ')">' . $ico($paths) . '</span>'; };
    $b_mech = $ban('#15803d', '#0b3d22', '<circle cx="32" cy="32" r="9"/><circle cx="32" cy="32" r="19"/><path d="M32 6v7M32 51v7M6 32h7M51 32h7M13.6 13.6l5 5M45.4 45.4l5 5M13.6 50.4l5-5M45.4 18.6l5-5"/>');
    $b_ai   = $ban('#0f766e', '#134e4a', '<rect x="18" y="18" width="28" height="28" rx="4"/><rect x="26" y="26" width="12" height="12"/><path d="M26 9v9M38 9v9M26 46v9M38 46v9M9 26h9M9 38h9M46 26h9M46 38h9"/>');
    $b_book = $ban('#4d7c0f', '#1a2e05', '<path d="M8 14h19a6 6 0 016 6v31a5 5 0 00-5-5H8zM56 14H37a6 6 0 00-6 6v31a5 5 0 015-5h20z"/>');
    $tj_jobs = function ($slugs, $key) {
        $c = get_transient($key);
        if (is_array($c)) { return $c; }
        $out = array('link' => '', 'jobs' => array());
        $base = 'https://techjobs360.com/wp-json/wp/v2/';
        $r = wp_remote_get($base . 'job-categories?slug=' . $slugs . '&_fields=id,link', array('timeout' => 6));
        $cat = (!is_wp_error($r) && 200 === wp_remote_retrieve_response_code($r)) ? json_decode(wp_remote_retrieve_body($r), true) : null;
        if (is_array($cat) && !empty($cat[0]['id'])) {
            $ids = array();
            foreach ($cat as $cc) { $ids[] = (int) $cc['id']; }
            $out['link'] = isset($cat[0]['link']) ? $cat[0]['link'] : '';
            $r = wp_remote_get($base . 'job-listings?job-categories=' . implode(',', $ids) . '&per_page=6&_embed=wp:featuredmedia&_fields=id,link,title,date,_embedded', array('timeout' => 8));
            $rows = (!is_wp_error($r) && 200 === wp_remote_retrieve_response_code($r)) ? json_decode(wp_remote_retrieve_body($r), true) : null;
            if (is_array($rows)) {
                foreach ($rows as $j) {
                    $t = html_entity_decode(wp_strip_all_tags(isset($j['title']['rendered']) ? $j['title']['rendered'] : ''), ENT_QUOTES, 'UTF-8');
                    $co = '';
                    if (false !== ($i = strripos($t, ' at '))) { $co = trim(substr($t, $i + 4)); $t = trim(substr($t, 0, $i)); }
                    $img = isset($j['_embedded']['wp:featuredmedia'][0]['source_url']) ? $j['_embedded']['wp:featuredmedia'][0]['source_url'] : '';
                    if ($t && !empty($j['link'])) { $out['jobs'][] = array('t' => $t, 'co' => $co, 'img' => $img, 'url' => $j['link']); }
                }
            }
        }
        set_transient($key, $out, $out['jobs'] ? HOUR_IN_SECONDS : 10 * MINUTE_IN_SECONDS);
        return $out;
    };
    $av_core = $tj_jobs('mechanical-engineering,process-manufacturing', 'av_tj_core_jobs');
    // Remote AI jobs feed removed 11 Dec 2026: mostly non-engineering roles (AdSense review).

    // Latest guides and the latest briefing, from the site itself.
    $q = new WP_Query(['post_type' => 'post', 'post_status' => 'publish', 'posts_per_page' => 20,
                       'ignore_sticky_posts' => true, 'no_found_rows' => true]);
    $guides = []; $brief = null;
    foreach ($q->posts as $p) {
        $t = get_the_title($p);
        if (stripos($t, 'Briefing') !== false || stripos($t, 'News for Engineers') !== false) {
            if (!$brief && stripos($t, 'Pumps, Valves') !== false) { $brief = $p; }
            continue;
        }
        if (count($guides) < 6) { $guides[] = $p; }
    }
    $cards = '';
    foreach ($guides as $p) {
        $label = 'GUIDE';
        foreach (get_the_category($p->ID) as $c) {
            if (strtolower($c->slug) === 'featured' || $c->parent === 0 && count(get_the_category($p->ID)) > 1) { continue; }
            $label = $c->name; break;
        }
        $ex = wp_strip_all_tags(get_the_excerpt($p));
        if (mb_strlen($ex) > 110) { $ex = rtrim(mb_substr($ex, 0, mb_strrpos(mb_substr($ex, 0, 110), ' ')), ' ,;:') . '…'; }
        $img = get_the_post_thumbnail_url($p, 'medium_large');
        $imgh = $img ? '<span class="gimg"><img src="' . esc_url($img) . '" alt="' . esc_attr(get_the_title($p)) . '" width="400" height="225" loading="lazy" decoding="async"></span>' : '';
        $cards .= '<a class="guide" href="' . esc_url(get_permalink($p)) . '">' . $imgh . '<span class="tag mono">' . esc_html(mb_strtoupper($label))
               . '</span><b>' . esc_html(get_the_title($p)) . '</b><span class="d">' . esc_html($ex)
               . '</span><span class="go">Read guide →</span></a>';
    }
    $brief_url = $brief ? get_permalink($brief) : home_url('/category/industry-news/');

    get_header();
    ?>
<main class="av-a" id="av-home">
<section class="dark hero"><div class="w"><div class="hero-row">
<div class="hero-text">
<p class="mono eyebrow">ENGINEERING &amp; AI CONSULTANCY · REMOTE, WORLDWIDE</p>
<h1>Independent engineering for electrolysers, pumps, valves and water.</h1>
<p class="lede">Avoltium helps equipment makers, EPCs and plant owners get designs, selections and specifications right before they are built. Led by Arun Babu, a mechanical engineer with 15+ years in R&amp;D and new product development, from concept to pilot.</p>
<div class="ctas"><a class="btn btn-volt" href="<?php echo esc_url($home . 'consulting/'); ?>">Book a 1-hour expert call <?php echo $arrow; ?></a><a class="btn btn-line" href="#av-guides">Read the engineering guides</a></div>
<p class="mono fine">USD 500 per expert call · Reviews and project support quoted per scope</p>
</div>
<aside class="sheet" aria-label="Scope sheet">
<div class="sheet-top mono"><span>SCOPE SHEET</span><span>AVT · REV 2026</span></div>
<dl>
<div><dt class="mono">ELECTROLYSERS</dt><dd>Alkaline, membraneless, AEM and PEM stacks and their balance of plant</dd></div>
<div><dt class="mono">PUMPS</dt><dd>Centrifugal, lobe, gear, screw and AODD</dd></div>
<div><dt class="mono">VALVES</dt><dd>Relief, globe and gate valves, specification to qualification testing</dd></div>
<div><dt class="mono">WATER</dt><dd>Feedwater quality, treatment trains and water consumption</dd></div>
<div><dt class="mono">METHODS</dt><dd>VA/VE cost reduction, DFMEA, design reviews, concept to pilot</dd></div>
<div><dt class="mono">AI</dt><dd>Engineering checks of AI tools and the numbers they produce</dd></div>
</dl>
<div class="sheet-foot mono">MODE: REMOTE-FIRST · SITE VISITS WHEN THE JOB NEEDS ONE</div>
</aside>
</div></div></section>

<section class="strip" aria-label="Experience"><div class="w">
<span class="mono">PRODUCT DEVELOPMENT EXPERIENCE AT</span><b>Xylem</b><b>PSG (Dover)</b><b>Weir Minerals</b><b>A green hydrogen electrolyser startup</b>
</div></section>

<section class="sec" id="av-services"><div class="w">
<div class="sec-head"><div><p class="mono kicker">01 · CONSULTING</p><h2>Six areas, one engineer who has built the hardware.</h2></div>
<p class="sec-note">Independent of any OEM, so the advice is about your plant, not a product to sell.</p></div>
<div class="grid">
<div class="card"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#15171A" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 7h8M8 10h8M8 13h8M8 16h8"/></svg><h3>Green hydrogen electrolysers</h3><p>Technology selection, sizing and balance of plant, with no stack of our own to sell you.</p><ul><li>Electrolyser sizing and technology selection</li><li>Lye, gas separation, cooling and feedwater loops</li><li>P&amp;ID reviews and vendor bid comparison</li></ul></div>
<div class="card"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#15171A" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="8"/><path d="M12 12 12 4M12 12l6.9 4M12 12l-6.9 4"/><circle cx="12" cy="12" r="1.6"/></svg><h3>Pumps</h3><p>Selection, sizing and troubleshooting for centrifugal and positive-displacement pumps.</p><ul><li>NPSH, system curve and duty point checks</li><li>Lobe, gear, screw and AODD selection</li><li>Cavitation, wear and seal failure reviews</li></ul></div>
<div class="card"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#15171A" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 8v8l9-4-9-4zM21 8v8l-9-4 9-4z"/><path d="M12 12V5M9 5h6"/></svg><h3>Valves</h3><p>Specification, testing and failure review for relief, globe and gate valves.</p><ul><li>Relief valve sizing and selection</li><li>Fugitive emission and pressure test requirements</li><li>Datasheet and vendor document review</li></ul></div>
<div class="card"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#15171A" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/><path d="M9 15a3 3 0 0 0 3 3"/></svg><h3>Water treatment</h3><p>Water quality, treatment trains and consumption for process plants and electrolysers.</p><ul><li>Feedwater limits: conductivity, TOC, silica</li><li>RO and EDI polishing trains</li><li>Water use and reject estimates</li></ul></div>
<div class="card"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#15171A" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="6" y="6" width="12" height="12" rx="2"/><path d="M10 10h4v4h-4zM9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/></svg><h3>AI for engineering</h3><p>Where AI tools help engineers, and where their numbers go wrong.</p><ul><li>Engineering checks of AI-generated calculations</li><li>Domain review for AI training and evaluation</li><li>Practical AI workflows for design teams</li></ul></div>
<div class="card"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#15171A" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 21h18M5 21V9l7-5 7 5v12"/><path d="M9 21v-6h6v6"/></svg><h3>Product development</h3><p>From concept to pilot, with cost and risk taken out along the way.</p><ul><li>VA/VE cost reduction</li><li>DFMEA and design reviews</li><li>Prototype and pilot planning</li></ul></div>
</div></div></section>

<section class="sec" style="padding-top:0"><div class="w" style="border-top:1px solid #DAD6CC;padding-top:64px">
<p class="mono kicker">02 · HOW IT WORKS</p><h2 style="margin-bottom:40px">Start with one call. Go further if it helps.</h2>
<div class="grid">
<div class="step on"><span class="mono">STEP 01</span><h3>Expert call</h3><p>Sixty minutes on your drawing, datasheet or failure. You leave with a clear next step.</p><p class="price">USD 500</p></div>
<div class="step"><span class="mono">STEP 02</span><h3>Written review</h3><p>A marked-up review of your specification, P&amp;ID or selection, with the reasons behind each change.</p><p class="price">Quoted per scope</p></div>
<div class="step"><span class="mono">STEP 03</span><h3>Project support</h3><p>Design and engineering hours alongside your team, with partner engineers for piping and electrical work.</p><p class="price">Quoted per scope</p></div>
</div></div></section>

<section class="sec dark" id="av-tools"><div class="w">
<div class="sec-head"><div><p class="mono kicker">03 · FREE TOOLS</p><h2>Run the numbers before you call.</h2></div><a class="more" href="<?php echo esc_url($home . 'calculators/'); ?>">All <?php echo function_exists('avx_calcs') ? count(avx_calcs()) : 10; ?> calculators</a></div>
<?php $avx_tiles = function_exists('av_calc_tiles') ? av_calc_tiles() : ''; if ($avx_tiles) : echo $avx_tiles; else : ?>
<div class="grid">
<a class="tool" href="<?php echo esc_url($home . 'lcoh-calculator/'); ?>"><span class="mono">LCOH · COST PER KG</span><b>LCOH calculator</b><span class="d">Levelised cost of hydrogen from power price, capacity factor and plant cost.</span><span class="go">Open calculator →</span></a>
<a class="tool" href="<?php echo esc_url($home . 'electrolyzer-calculator/'); ?>"><span class="mono">STACK · POWER · OUTPUT</span><b>Electrolyser calculator</b><span class="d">Electrolyser power and hydrogen production for your plant.</span><span class="go">Open calculator →</span></a>
<a class="tool" href="<?php echo esc_url($home . 'water-consumption-treatment-calculator/'); ?>"><span class="mono">WATER · TREATMENT</span><b>Water consumption &amp; treatment</b><span class="d">How much water an electrolyser plant needs and how it must be treated.</span><span class="go">Open calculator →</span></a>
<a class="tool" href="<?php echo esc_url($home . 'hydrogen-storage-calculator/'); ?>"><span class="mono">H₂ · STORAGE · KG</span><b>Hydrogen storage</b><span class="d">Kilograms of hydrogen in a vessel or cylinder bank, with real-gas density.</span><span class="go">Open calculator →</span></a>
<a class="tool" href="<?php echo esc_url($home . 'pump-power-calculator/'); ?>"><span class="mono">PUMPS · POWER · MOTOR</span><b>Pump power</b><span class="d">Shaft power, electrical input and IEC motor size from flow and head.</span><span class="go">Open calculator →</span></a>
<a class="tool" href="<?php echo esc_url($home . 'npsh-calculator/'); ?>"><span class="mono">PUMPS · CAVITATION</span><b>NPSH available</b><span class="d">NPSH available and margin, with water properties built in.</span><span class="go">Open calculator →</span></a>
</div>
<?php endif; ?>
</div></section>

<section class="sec" id="av-guides"><div class="w">
<div class="sec-head"><div><p class="mono kicker">04 · LATEST ARTICLES</p><h2>New from the engineering desk.</h2></div><a class="more" href="<?php echo esc_url($home . 'category/technical-insights/'); ?>">All articles</a></div>
<div class="grid"><?php echo $cards; ?></div>
</div></section>

<section class="sec" id="av-learn" style="padding-top:0"><div class="w" style="border-top:1px solid #DAD6CC;padding-top:64px">
<div class="sec-head"><div><p class="mono kicker">05 · LEARNING PATHS</p><h2>The best courses for engineers, in the right order.</h2></div><a class="more" href="<?php echo esc_url($home . 'learning-paths/'); ?>">All learning paths</a></div>
<div class="grid">
<a class="guide" href="<?php echo esc_url($home . 'mechanical-engineering-learning-path/'); ?>"><?php echo $b_mech; ?><span class="tag mono">MECHANICAL</span><b>Mechanical Engineering Learning Path</b><span class="d">Thermodynamics, fluids, strength of materials, heat transfer and machine design, from basics to simulation.</span><span class="go">Open path →</span></a>
<a class="guide" href="<?php echo esc_url($home . 'ai-for-engineers-learning-path/'); ?>"><?php echo $b_ai; ?><span class="tag mono">AI</span><b>AI for Engineers Learning Path</b><span class="d">Python first, then machine learning and deep learning, with courses chosen for working engineers.</span><span class="go">Open path →</span></a>
<a class="guide" href="<?php echo esc_url($home . 'ai-courses/'); ?>"><?php echo $b_book; ?><span class="tag mono">FREE LESSONS</span><b>Free AI Courses on Avoltium</b><span class="d">Our own lesson-by-lesson courses, with exercises and quizzes.</span><span class="go">Start learning →</span></a>
</div>
<div class="av-lib"><div class="av-lib-t"><p class="mono">NEW · FREE COURSE LIBRARY</p><b>Free courses from MIT, IITs, TU Delft and more, checked every week.</b><span>Seven engineering, computer science and AI streams, with level, length and certificate terms on every course.</span><div class="av-lib-c"><a href="<?php echo esc_url($home . 'free-mechanical-engineering-courses/'); ?>">Mechanical</a><a href="<?php echo esc_url($home . 'free-aerospace-engineering-courses/'); ?>">Aerospace</a><a href="<?php echo esc_url($home . 'free-electrical-electronics-courses/'); ?>">Electrical</a><a href="<?php echo esc_url($home . 'free-civil-engineering-courses/'); ?>">Civil</a><a href="<?php echo esc_url($home . 'free-chemical-process-engineering-courses/'); ?>">Chemical &amp; process</a><a href="<?php echo esc_url($home . 'free-computer-science-it-courses/'); ?>">Computer science</a><a href="<?php echo esc_url($home . 'free-ai-machine-learning-courses/'); ?>">AI &amp; ML</a></div></div><a class="btn btn-volt" href="<?php echo esc_url($home . 'free-courses/'); ?>">Browse free courses →</a></div>
</div></section>

<?php if (!empty($av_core['jobs'])) : ?>
<section class="sec" id="av-core-jobs" style="padding-top:0"><div class="w" style="border-top:1px solid #DAD6CC;padding-top:64px">
<div class="sec-head"><div><p class="mono kicker">06 · ENGINEERING JOBS</p><h2>Latest mechanical and process engineering jobs.</h2></div><a class="more" href="<?php echo esc_url($av_core['link'] ? $av_core['link'] : 'https://techjobs360.com/'); ?>">All engineering jobs</a></div>
<div class="grid">
<?php foreach ($av_core['jobs'] as $j) : ?>
<a class="guide" href="<?php echo esc_url($j['url']); ?>" target="_blank" rel="noopener"><?php if ($j['img']) : ?><span class="gimg"><img src="<?php echo esc_url($j['img']); ?>" alt="<?php echo esc_attr($j['t']); ?>" loading="lazy" decoding="async"></span><?php endif; ?><span class="tag mono">JOB<?php echo $j['co'] ? ' · ' . esc_html(strtoupper($j['co'])) : ''; ?></span><b><?php echo esc_html($j['t']); ?></b><span class="go">View on TechJobs360 →</span></a>
<?php endforeach; ?>
</div></div></section>
<?php endif; ?>

<section class="sec dark contact" id="av-contact"><div class="w">
<div style="flex:1 1 600px;min-width:0"><p class="mono kicker">07 · CONTACT</p><h2>Have a drawing, a datasheet or a failure on your desk?</h2><p class="l">Send a short note on what you are working on. Remote-first, worldwide, with site visits when the job needs one.</p></div>
<div class="links"><a class="btn btn-volt" href="mailto:hello@avoltium.in">hello@avoltium.in <?php echo $arrow; ?></a><a class="btn btn-line" href="https://www.linkedin.com/company/avoltium">Avoltium on LinkedIn <?php echo $arrow; ?></a></div>
</div></section>
</main>
<?php
    get_footer();
    exit;
}, 1);
