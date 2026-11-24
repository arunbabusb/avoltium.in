/**
 * Avoltium design A on the calculator pages ("Graphite & Volt").
 *
 * The calculators carry their own inline colours (slate, emerald and sky
 * blue). This only re-colours them, by matching those inline colours: no
 * calculator code or maths is touched. Deactivate this snippet to get the
 * original colours back. Also names every input for screen readers and uses
 * the system font inside the calculators, so nothing reflows while fonts load.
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
/* Electrolyser calculator (#avo-calc-wrapper): its own colour variables */
body.av-calc #avo-calc-wrapper{--bg-color:#15171A;--panel-bg:#1B1E22;--panel-border:#2F343A;--text-main:#F5F3EE;--text-muted:#B9BEC4;--accent:#C8F04A;--accent-hover:#B8E23A;--accent-glow:rgba(200,240,74,.14);background-color:#15171A!important}
body.av-calc #avo-calc-wrapper .calc-header{background:none!important}
body.av-calc #avo-calc-wrapper .unit-btn.active{background:rgba(200,240,74,.10)!important}
body.av-calc #avo-calc-wrapper .equation-box{color:#C8F04A!important;background:#0F1113!important;border-color:#2F343A!important}
body.av-calc #avo-calc-wrapper .equation-box .result-highlight{background:rgba(200,240,74,.14)!important;border-color:rgba(200,240,74,.35)!important}
body.av-calc #avo-calc-wrapper .final-box{background:#1B1E22!important;border-color:rgba(200,240,74,.35)!important}
body.av-calc #avo-calc-wrapper .calc-btn{color:#15171A!important;box-shadow:none!important}
body.av-calc #avo-calc-wrapper .input-group input,body.av-calc #avo-calc-wrapper .input-group select{background:#0F1113!important}
body.av-calc #avo-calc-wrapper .cta-box p{color:#D9DCDF!important}
body.av-calc #avo-calc-wrapper .cta-box a{color:#15171A!important;background:#C8F04A!important}
/* Water calculator (#avo-water-wrapper): its own colour variables */
body.av-calc #avo-water-wrapper{--primary:#C8F04A;--secondary:#9BC23A;--bg-color:#15171A;--border-color:#2F343A;--text-main:#F5F3EE;background-color:#15171A!important;background-image:none!important;box-shadow:0 25px 50px -12px rgba(0,0,0,.6)!important}
body.av-calc #avo-water-wrapper .btn-calc{color:#15171A!important}
body.av-calc #avo-water-wrapper .btn-calc:hover{box-shadow:0 10px 20px rgba(200,240,74,.25)!important}
body.av-calc #avo-water-wrapper .result-block.highlight{background:rgba(200,240,74,.06)!important}
body.av-calc #avo-water-wrapper input:focus,body.av-calc #avo-water-wrapper select:focus{box-shadow:0 0 0 2px rgba(200,240,74,.3)!important}
body.av-calc #avo-water-wrapper input[type=range]::-webkit-slider-thumb{box-shadow:0 0 8px rgba(200,240,74,.5)!important}
/* inputs */
.av-calc input[type=number],.av-calc input[type=text],.av-calc select{background:#0F1113!important;color:#F5F3EE!important;border:1px solid #4A5058!important;border-radius:6px!important}
.av-calc input:focus,.av-calc select:focus{outline:2px solid #C8F04A!important;outline-offset:1px;border-color:#C8F04A!important}
.av-calc input[type=range]{accent-color:#C8F04A}
/* system font: no reflow when the web fonts arrive */
body.av-calc #avo-calc-wrapper{--font-family:system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
body.av-calc #avo-calc-wrapper,body.av-calc #avo-water-wrapper,body.av-calc .td-page-content [style*="Inter"]{font-family:system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif!important}
/* helper text bright enough to read on the dark panels */
body.av-calc .eli5-text{color:#C9CDD3!important}
CSS
    . "</style>\n";
}, 150);

/* Names for every calculator input, matching its visible label, so screen readers read them out. */
add_filter('the_content', function ($html) {
    if (!is_page(['lcoh-calculator', 'electrolyzer-calculator', 'water-consumption-treatment-calculator'])) { return $html; }
    $names = [
        'lcoh-capacity' => 'System capacity (MW)', 'lcoh-capex' => 'Total CAPEX ($/kW)',
        'lcoh-efficiency' => 'Efficiency (kWh/kg H2)', 'lcoh-elec' => 'Electricity price ($/kWh)',
        'lcoh-cf' => 'Capacity factor (%)', 'lcoh-ceiling' => 'Price ceiling ($/kWh)',
        'lcoh-wacc' => 'Discount rate / WACC (%)', 'lcoh-life' => 'Plant lifetime (years)',
        'lcoh-opex' => 'Fixed OPEX (% of CAPEX)',
        'input-target' => 'Target hydrogen production', 'input-target-unit' => 'Production unit',
        'input-hours' => 'Operating hours per day', 'input-tech' => 'Electrolyser technology',
        'input-energy' => 'Stack specific energy (kWh/kg)', 'input-ro' => 'RO recovery rate (%)',
        'input-capex' => 'Estimated CAPEX ($/kW)',
        'h2_target' => 'Hydrogen production target', 'h2_unit' => 'Production unit',
        'tech_type' => 'Electrolyser technology', 'efficiency' => 'System efficiency (kWh/kg)',
        'cooling_type' => 'Cooling architecture', 'water_source' => 'Raw water source',
    ];
    foreach ($names as $id => $label) {
        $html = str_replace('id="' . $id . '"', 'id="' . $id . '" aria-label="' . esc_attr($label) . '"', $html);
    }
    $html = str_replace('class="curve-price"', 'class="curve-price" aria-label="Price ($/kWh)"', $html);
    $html = str_replace('class="curve-hours"', 'class="curve-hours" aria-label="Hours per year at this price"', $html);
    return $html;
}, 20);
