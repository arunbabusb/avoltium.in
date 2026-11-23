/**
 * Avoltium design A on the calculator pages ("Graphite & Volt").
 *
 * The calculators carry their own inline colours (slate, emerald and sky
 * blue). This only re-colours them, by matching those inline colours: no
 * calculator code or maths is touched. Deactivate this snippet to get the
 * original colours back.
 */
add_filter('body_class', function ($classes) {
    if (is_page(['lcoh-calculator', 'electrolyzer-calculator', 'water-consumption-treatment-calculator', 'calculators'])) {
        $classes[] = 'av-calc';
    }
    return $classes;
});

add_action('wp_head', function () {
    if (!is_page(['lcoh-calculator', 'electrolyzer-calculator', 'water-consumption-treatment-calculator', 'calculators'])) { return; }
    echo '<style id="av-design-a-calculators">' . <<<'CSS'
/* panels */
.av-calc [style*="background: #0f172a"],.av-calc [style*="background:#0f172a"],.av-calc [style*="background-color: #0f172a"]{background:#15171A!important}
.av-calc [style*="background: #020617"],.av-calc [style*="background:#020617"],.av-calc [style*="background-color: #020617"]{background:#0F1113!important}
.av-calc [style*="background: #1e293b"],.av-calc [style*="background:#1e293b"],.av-calc [style*="background-color: #1e293b"]{background:#1B1E22!important}
.av-calc [style*="background: #111827"],.av-calc [style*="background:#111827"]{background:#15171A!important}
.av-calc [style*="border: 1px solid #1e293b"],.av-calc [style*="border: 1px solid #334155"],.av-calc [style*="border:1px solid #334155"],.av-calc [style*="border-color: #334155"]{border-color:#2F343A!important}
/* emerald and sky blue accents become lime */
.av-calc [style*="color: #10b981"],.av-calc [style*="color:#10b981"],.av-calc [style*="color: #34d399"],.av-calc [style*="color: #38bdf8"],.av-calc [style*="color:#38bdf8"],.av-calc [style*="color: #60a5fa"],.av-calc [style*="color: #3b82f6"]{color:#C8F04A!important}
.av-calc [style*="background: #10b981"],.av-calc [style*="background:#10b981"],.av-calc [style*="background-color: #10b981"],
.av-calc [style*="background: #3b82f6"],.av-calc [style*="background:#3b82f6"],.av-calc [style*="background: #38bdf8"],.av-calc [style*="background: #0ea5e9"]{background:#C8F04A!important;color:#15171A!important}
.av-calc [style*="border-color: #10b981"],.av-calc [style*="border: 1px solid #10b981"],.av-calc [style*="border-left: 4px solid #10b981"],.av-calc [style*="border-left: 4px solid #38bdf8"],.av-calc [style*="border: 2px solid #10b981"]{border-color:#C8F04A!important}
.av-calc [style*="linear-gradient"]{background-image:none!important}
/* greys: slightly warmer, same contrast or better */
.av-calc [style*="color: #94a3b8"],.av-calc [style*="color:#94a3b8"]{color:#B9BEC4!important}
.av-calc [style*="color: #64748b"],.av-calc [style*="color:#64748b"]{color:#9AA0A7!important}
.av-calc [style*="color: #cbd5e1"],.av-calc [style*="color: #e2e8f0"],.av-calc [style*="color: #f8fafc"]{color:#EEEDE8!important}
/* inputs */
.av-calc input[type=number],.av-calc input[type=text],.av-calc select{background:#0F1113!important;color:#F5F3EE!important;border:1px solid #4A5058!important;border-radius:6px!important}
.av-calc input:focus,.av-calc select:focus{outline:2px solid #C8F04A!important;outline-offset:1px;border-color:#C8F04A!important}
.av-calc input[type=range]{accent-color:#C8F04A}
CSS
    . "</style>\n";
}, 150);
