/**
 * Avoltium calculators v2: icon, header strip, sources and related calculators.
 *
 * Adds a header strip with the calculator's own icon above each calculator,
 * and "Method and sources" plus "Related calculators" below it. Puts an icon
 * card grid on /calculators/ and gives the home page tiles their icons.
 * It only adds HTML around the page content: no calculator input, script or
 * maths is touched. Deactivate this snippet to get the pages back as before.
 * Pages are switched on one at a time through AVX_LIVE.
 */
if (!defined('AVX_LIVE')) {
    define('AVX_LIVE', 'all,home');
}

function avx_calcs() {
    return [
        'lcoh-calculator' => ['LCOH calculator', 'h2', 'Levelised cost of hydrogen per kg, split into capital, running and power cost.', 'Plant size, CAPEX, efficiency, power price, capacity factor, WACC', '$ / kg H₂', 'USD', [], ['electrolyzer-calculator', 'water-consumption-treatment-calculator', 'hydrogen-storage-calculator']],
        'electrolyzer-calculator' => ['Electrolyser sizing', 'h2', 'Plant power, daily energy, raw water and an order-of-magnitude stack CAPEX from your hydrogen target.', 'H₂ target, hours per day, technology, kWh/kg, RO recovery', 'MW · L/day · $', 'Metric and field units', [], ['lcoh-calculator', 'water-consumption-treatment-calculator', 'ro-recovery-calculator']],
        'water-consumption-treatment-calculator' => ['Electrolyser water use', 'water', 'Pure water, cooling loss, raw water intake and reject for an electrolyser plant.', 'H₂ rate, technology, kWh/kg, cooling type, water source', 'L/hr', 'kg/hr, t/day, Nm³/hr', [], ['ro-recovery-calculator', 'electrolyzer-calculator', 'lcoh-calculator']],
        'hydrogen-storage-calculator' => ['Hydrogen storage', 'h2', 'Kilograms of hydrogen in a vessel or cylinder bank, from real-gas density.', 'Vessel volume, count, pressures, temperature', 'kg H₂', 'Metric', [
            'Compressibility of hydrogen: E. W. Lemmon, M. L. Huber and J. W. Leachman, "Revised standardized equation for hydrogen gas densities for fuel consumption applications", J. Res. NIST 113, 341 (2008). Valid 220 to 1,000 K and up to 70 MPa.',
            'Density: ρ = p M / (Z R T), with M = 2.01588 g/mol and R = 8.314462618 J/(mol·K).',
        ], ['electrolyzer-calculator', 'lcoh-calculator', 'pipe-pressure-drop-calculator']],
        'hydrogen-unit-converter' => ['Hydrogen unit converter', 'h2', 'Kilograms, Nm³, scf, MWh and GJ of hydrogen, with the water, oxygen and electrolyser power behind them.', 'Amount and unit, rate, system kWh/kg', 'kg · Nm³ · scf · MWh · MW', 'kg, t, Nm³, scf, MWh, GJ, MMBtu', [
            'Real-gas density: E. W. Lemmon, M. L. Huber and J. W. Leachman, J. Res. NIST 113, 341 (2008).',
            'Heating values: LHV 120.0 MJ/kg and HHV 141.9 MJ/kg, as listed by the US DOE Hydrogen Program (Hydrogen Fuel Basics) and the H2 Tools Hydrogen Data Book.',
            'Water and oxygen from the reaction 2 H₂O → 2 H₂ + O₂ and standard atomic weights.',
        ], ['electrolyzer-calculator', 'hydrogen-storage-calculator', 'lcoh-calculator']],
        'pump-power-calculator' => ['Pump power and motor size', 'pump', 'Hydraulic, shaft and electrical power, an IEC motor size and the yearly energy cost.', 'Flow, head, density, pump and motor efficiency', 'kW · kWh/yr', 'm³/h, L/s, US gpm · m, ft', [
            'Hydraulic power P = ρ g Q H, with g = 9.80665 m/s² (standard gravity).',
            'Motor margins in the style of API 610 (Centrifugal pumps for petroleum, petrochemical and natural gas industries).',
            'Motor sizes from the IEC standard output series (IEC 60072-1).',
        ], ['npsh-calculator', 'pump-affinity-laws-calculator', 'pipe-pressure-drop-calculator']],
        'npsh-calculator' => ['NPSH available', 'pump', 'NPSH available from tank, pipe and liquid, and the margin over the pump’s NPSH3.', 'Temperature, surface pressure, level, flow, suction pipe, NPSH3', 'm · margin', 'Metric', [
            'Water vapour pressure: IAPWS-IF97 saturation equation (region 4).',
            'Water density: G. S. Kell, J. Chem. Eng. Data 20, 97 (1975), 0 to 150 °C.',
            'Friction factor: Colebrook equation, C. F. Colebrook, J. Inst. Civil Eng. 11, 133 (1939).',
            'NPSH margin guidance: ANSI/HI 9.6.1, Rotodynamic Pumps Guideline for NPSH Margin.',
        ], ['pump-power-calculator', 'pipe-pressure-drop-calculator', 'pump-affinity-laws-calculator']],
        'pump-affinity-laws-calculator' => ['Pump affinity laws', 'pump', 'New flow, head and power after a speed change or an impeller trim.', 'Old and new speed or diameter, flow, head, power', 'Q · H · P', 'm³/h, L/s, US gpm', [
            'Affinity laws: Q ∝ N, H ∝ N², P ∝ N³ (and the same with impeller diameter for small trims).',
            'Background: I. J. Karassik et al., Pump Handbook, 4th ed., McGraw-Hill (2008).',
        ], ['pump-power-calculator', 'npsh-calculator', 'valve-cv-calculator']],
        'pipe-pressure-drop-calculator' => ['Pipe pressure drop', 'pipe', 'Velocity, Reynolds number, friction factor and pressure drop for a liquid line.', 'Liquid, flow, pipe size, length, roughness, fittings, height', 'bar · m · m/s', 'Metric, Sch 40 sizes', [
            'Darcy–Weisbach equation with the Colebrook friction factor (C. F. Colebrook, J. Inst. Civil Eng. 11, 133, 1939).',
            'Water density: G. S. Kell, J. Chem. Eng. Data 20, 97 (1975).',
            'Steel pipe sizes: ASME B36.10M. Fitting K values vary between sources; Crane Technical Paper 410 is a common one.',
        ], ['npsh-calculator', 'pump-power-calculator', 'valve-cv-calculator']],
        'valve-cv-calculator' => ['Control valve Cv', 'valve', 'Required Cv for a liquid, with checks for choked flow and flashing.', 'Liquid, flow, inlet and outlet pressure, FL, rated Cv', 'Cv · Kv', 'm³/h, bar', [
            'Sizing equations for incompressible flow: IEC 60534-2-1, Industrial-process control valves, Part 2-1: Flow capacity (also published as ANSI/ISA-75.01.01). Valve the same size as the pipe (Fp = 1).',
            'Water vapour pressure: IAPWS-IF97 saturation equation; density: Kell (1975).',
        ], ['pipe-pressure-drop-calculator', 'pump-power-calculator', 'pump-affinity-laws-calculator']],
        'pressure-head-converter' => ['Pressure and head converter', 'pump', 'Bar, kPa, psi, kgf/cm² and head in metres or feet of any liquid.', 'Value and unit, liquid density', 'bar · psi · m · ft', 'bar, kPa, MPa, psi, kgf/cm², atm, mmHg, m, ft', [
            'Hydrostatics: p = ρ g h, with standard gravity g = 9.80665 m/s².',
            'Unit factors from NIST Special Publication 811, Guide for the Use of the International System of Units (SI).',
        ], ['pump-power-calculator', 'npsh-calculator', 'pump-affinity-laws-calculator']],
        'tank-volume-calculator' => ['Tank volume', 'water', 'Total and liquid volume, and percent full, for vertical, horizontal and rectangular tanks.', 'Shape, diameter or width, length, liquid level', 'm³ · L · US gal · %', 'm, mm, cm, ft, in', [
            'Geometry: cylinder and box volumes; circular segment area for a part-full horizontal cylinder.',
            'Volume factor: 1 m³ = 264.172 US gallons (NIST Special Publication 811).',
        ], ['pipe-pressure-drop-calculator', 'npsh-calculator', 'water-consumption-treatment-calculator']],
        'ro-recovery-calculator' => ['RO recovery and mass balance', 'water', 'Permeate and reject flows, their TDS and the concentration factor across an RO unit.', 'Feed or permeate flow, recovery, feed TDS, salt rejection', 'flow · mg/L', 'Any flow unit', [
            'Flow and salt balance across the membrane; permeate TDS from the average feed-side concentration, Cf × ln(1/(1−r)) / r.',
            'Design background: DuPont FilmTec Reverse Osmosis Membranes Technical Manual.',
        ], ['water-consumption-treatment-calculator', 'electrolyzer-calculator', 'npsh-calculator']],
    ];
}

function avx_cat($c) {
    return ['h2' => 'HYDROGEN', 'pump' => 'PUMPS', 'pipe' => 'PIPING', 'valve' => 'VALVES', 'water' => 'WATER TREATMENT'][$c];
}

function avx_icon($slug, $px = 26) {
    $p = [
        'lcoh-calculator' => '<path d="M3 12.5V4h8.5L21 13.5 12.5 22z"/><circle cx="7.5" cy="8.5" r="1.4"/><path d="M14.6 11.6c-.7-.7-1.7-.9-2.5-.5-1 .5-1 1.7 0 2.2l1.5.7c1 .5 1 1.7 0 2.2-.8.4-1.8.2-2.5-.5M12.9 10.2v1M12.9 16.6v1"/>',
        'electrolyzer-calculator' => '<rect x="3" y="9" width="18" height="12" rx="1.5"/><path d="M7.5 9v12M12 9v12M16.5 9v12M13 1.5 10.5 5h3l-2.5 3"/>',
        'water-consumption-treatment-calculator' => '<path d="M12 2.5s6.5 7 6.5 11.5a6.5 6.5 0 0 1-13 0C5.5 9.5 12 2.5 12 2.5z"/><path d="M8.5 14.5c1.1.9 2.4.9 3.5 0s2.4-.9 3.5 0"/>',
        'hydrogen-storage-calculator' => '<rect x="7" y="3" width="10" height="18" rx="5"/><path d="M10 9v6M14 9v6M10 12h4M12 1v2"/>',
        'pump-power-calculator' => '<circle cx="10" cy="14" r="6.5"/><path d="M13.5 8.5V3h6v7.5h-3.4"/><path d="M10 14l3-2.5M10 14l-3.5-1M10 14l.6 3.8"/>',
        'npsh-calculator' => '<circle cx="8" cy="7" r="2.5"/><circle cx="16" cy="5.5" r="1.5"/><circle cx="14" cy="12" r="3"/><path d="M3 19h15M15.5 16.5l2.5 2.5-2.5 2.5"/>',
        'pump-affinity-laws-calculator' => '<path d="M3.5 18a8.5 8.5 0 1 1 17 0"/><path d="M12 18l4.5-5.5M12 6.5V9M5.8 11.2l1.8 1.3M18.2 11.2l-1.8 1.3"/><circle cx="12" cy="18" r="1.2"/>',
        'pipe-pressure-drop-calculator' => '<path d="M2 11h20M2 18h20M4 9v11M20 9v11M8 14.5h7M13 12.5l2 2-2 2M5 3.5l4.5 1.5 4.5 1 4.5 2"/>',
        'valve-cv-calculator' => '<path d="M3 11l9 5-9 5zM21 11l-9 5 9 5zM12 16V8M7.5 8a4.5 4.5 0 0 1 9 0z"/>',
        'hydrogen-unit-converter' => '<path d="M4 8h14M15 5l3 3-3 3M20 16H6M9 13l-3 3 3 3"/>',
        'pressure-head-converter' => '<path d="M4 3v18M2.5 6H4M2.5 10H4M2.5 14H4M2.5 18H4"/><circle cx="15" cy="12" r="6.5"/><path d="M15 12l3.5-3M11 16h8"/>',
        'tank-volume-calculator' => '<path d="M5 5c0-1.7 3.1-2.5 7-2.5s7 .8 7 2.5v14c0 1.7-3.1 2.5-7 2.5S5 20.7 5 19z"/><path d="M5 12c0 1.7 3.1 2.5 7 2.5s7-.8 7-2.5"/><path d="M8.5 17v2M12 17.5v2M15.5 17v2"/>',
        'ro-recovery-calculator' => '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 12h18" stroke-dasharray="2 2.2"/><path d="M6 8.5h8M12 6.8l2 1.7-2 1.7M18 15.5h-8M12 13.8l-2 1.7 2 1.7"/>',
    ];
    return '<svg class="avx-svg" width="' . (int) $px . '" height="' . (int) $px . '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' . ($p[$slug] ?? '') . '</svg>';
}

function avx_live($slug) {
    $live = array_map('trim', explode(',', AVX_LIVE));
    return in_array('all', $live, true) || in_array($slug, $live, true);
}

function avx_card($slug, $c, $small = false) {
    return '<a class="avx-card' . ($small ? ' sm' : '') . '" href="' . esc_url(home_url('/' . $slug . '/')) . '">'
        . '<span class="avx-ic">' . avx_icon($slug) . '</span>'
        . '<span class="avx-k">' . avx_cat($c[1]) . '</span>'
        . '<b>' . esc_html($c[0]) . '</b>'
        . '<span class="avx-d">' . esc_html($c[2]) . '</span>'
        . ($small ? '' : '<span class="avx-io"><span>In:</span> ' . esc_html($c[3]) . '</span><span class="avx-io"><span>Out:</span> ' . esc_html($c[4]) . '</span>')
        . '<span class="avx-go">Open calculator →</span></a>';
}

/* Icon card grid, grouped. Used on /calculators/ and, without groups, on the home page. */
function avx_grid($grouped = true) {
    $all = avx_calcs();
    if (!$grouped) {
        $h = '<div class="avx-grid">';
        foreach ($all as $s => $c) { $h .= avx_card($s, $c, true); }
        return $h . '</div>';
    }
    $groups = ['Hydrogen' => ['h2'], 'Pumps, piping and valves' => ['pump', 'pipe', 'valve'], 'Water treatment' => ['water']];
    $h = '<div class="avx-hub">';
    foreach ($groups as $label => $cats) {
        $h .= '<h2 class="avx-gh">' . esc_html($label) . '</h2><div class="avx-grid">';
        foreach ($all as $s => $c) { if (in_array($c[1], $cats, true)) { $h .= avx_card($s, $c); } }
        $h .= '</div>';
    }
    return $h . '</div>';
}

/* Home page tiles (called by the home page snippet when this one is active). */
function av_calc_tiles() {
    return avx_live('home') ? avx_grid(false) : '';
}

add_filter('the_content', function ($html) {
    if (is_admin() || doing_action('wp_head') || !is_page()) { return $html; }
    $calcs = avx_calcs();
    $slug = get_post_field('post_name', get_queried_object_id());
    if ($slug === 'calculators' && avx_live('calculators') && strpos($html, 'avx-hub') === false) {
        // Swap the plain list of links for the icon grid; the descriptions below stay.
        $html = preg_replace('~<p><strong>Hydrogen:</strong>.*?</p>~s', '', $html, 1);
        $pos = strpos($html, '</p>');
        return $pos === false ? avx_grid() . $html : substr($html, 0, $pos + 4) . avx_grid() . substr($html, $pos + 4);
    }
    if (!isset($calcs[$slug]) || !avx_live($slug) || strpos($html, 'avx-head') !== false) { return $html; }
    if (!preg_match('~class="avc"|avo-calc-wrapper|avo-water-wrapper|lcoh-capacity~', $html)) { return $html; }
    $c = $calcs[$slug];
    $head = '<div class="avx-head"><span class="avx-ic lg">' . avx_icon($slug, 30) . '</span><div class="avx-hb">'
        . '<p class="avx-k">' . avx_cat($c[1]) . ' · FREE CALCULATOR</p>'
        . '<p class="avx-lead">' . esc_html($c[2]) . '</p>'
        . '<ul class="avx-badges"><li>Runs in your browser</li><li>Nothing is stored</li><li>' . esc_html($c[5]) . '</li></ul></div></div>';
    $foot = '';
    if ($c[6]) {
        $foot .= '<div class="avx-src"><h2>Method and sources</h2><ul>';
        foreach ($c[6] as $s) { $foot .= '<li>' . esc_html($s) . '</li>'; }
        $foot .= '</ul><p>Results are for early studies. Check them against vendor data and your project specification before you design to them.</p></div>';
    }
    $foot .= '<div class="avx-rel"><h2>Related calculators</h2><div class="avx-grid">';
    foreach ($c[7] as $r) { if (isset($calcs[$r])) { $foot .= avx_card($r, $calcs[$r], true); } }
    $foot .= '</div><p class="avx-all"><a href="' . esc_url(home_url('/calculators/')) . '">See all ' . count($calcs) . ' engineering calculators →</a></p></div>';
    return $head . $html . $foot;
}, 20);

add_action('wp_head', function () {
    if (!is_page() && !is_front_page()) { return; }
    $slug = is_front_page() ? 'home' : get_post_field('post_name', get_queried_object_id());
    if (!avx_live($slug) || ($slug !== 'home' && $slug !== 'calculators' && !isset(avx_calcs()[$slug]))) { return; }
    echo '<style id="avx-calc-v2">' . <<<'CSS'
.avx-head,.avx-src,.avx-rel,.avx-hub,.avx-grid{--ink:#15171A;--ink2:#1B1E22;--line:#2F343A;--volt:#C8F04A;--txt:#F5F3EE;--mut:#B9BEC4;box-sizing:border-box}
.avx-head *,.avx-rel *,.avx-hub *,.avx-grid *{box-sizing:border-box}
.avx-head{display:flex;gap:16px;align-items:flex-start;max-width:980px;margin:4px auto 14px;padding:18px 20px;border:1px solid #E3E1DA;border-left:4px solid var(--volt);border-radius:12px;background:#FAFAF7}
.avx-ic{display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto;width:44px;height:44px;border-radius:10px;background:var(--volt);color:var(--ink)}
.avx-ic.lg{width:56px;height:56px;border-radius:12px}
.avx-svg{display:block}
.avx-hb{min-width:0}
.avx-k{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;letter-spacing:.08em;color:#5A5F66;margin:0 0 4px!important}
.avx-lead{font-size:16px;line-height:1.5;color:var(--ink);margin:0 0 10px!important}
.avx-badges{display:flex;flex-wrap:wrap;gap:6px;list-style:none;margin:0!important;padding:0!important}
.avx-badges li{margin:0!important;padding:3px 10px;border-radius:99px;background:#ECEBE5;color:#2A2E33;font-size:12.5px;line-height:1.5}
.avx-badges li::before{content:none!important}
.avx-src,.avx-rel{max-width:980px;margin:28px auto 0}
.avx-src{padding:18px 20px;border:1px solid #E3E1DA;border-radius:12px;background:#FAFAF7}
.avx-src h2,.avx-rel h2{font-size:22px;margin:0 0 12px!important}
.avx-src ul{margin:0 0 10px 18px!important}.avx-src li{font-size:15px;line-height:1.55;margin:0 0 6px}
.avx-src p{font-size:14px;color:#5A5F66;margin:0!important}
.avx-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}
.avx-card{display:flex;flex-direction:column;gap:8px;min-width:0;padding:18px;border-radius:12px;background:var(--ink);border:1px solid var(--line);color:var(--txt)!important;text-decoration:none!important;transition:border-color .15s,transform .15s}
.avx-card:hover,.avx-card:focus-visible{border-color:var(--volt);transform:translateY(-2px)}
.avx-card:focus-visible{outline:2px solid var(--volt);outline-offset:2px}
.avx-card .avx-k{color:#8D939A;margin:4px 0 0!important}
.avx-card b{font-size:19px;line-height:1.25;color:var(--txt)}
.avx-card .avx-d{font-size:14.5px;line-height:1.5;color:var(--mut)}
.avx-card .avx-io{font-size:13px;line-height:1.45;color:#D9DCDF}.avx-card .avx-io span{color:var(--volt);font-weight:600}
.avx-card .avx-go{margin-top:auto;padding-top:4px;font-weight:600;font-size:14.5px;color:var(--volt)}
.avx-card.sm{display:grid;grid-template-columns:44px 1fr;column-gap:14px;row-gap:4px;align-content:start}.avx-card.sm .avx-ic{grid-row:1/span 4}.avx-card.sm .avx-k{margin:0!important}
.avx-hub{margin:18px 0 30px}.avx-gh{font-size:22px;margin:26px 0 12px!important}
.avx-all{margin:14px 0 0!important;font-weight:600}
.av-a .avx-grid{margin-top:4px}
body.av-calc button[onclick*="runLCOHMath"],body.av-calc [style*="rgb(16, 185, 129)"]{background:#C8F04A!important;color:#15171A!important}
body.av-calc button[onclick*="runLCOHMath"]:hover{background:#B8E23A!important}
@media (max-width:600px){.avx-head{padding:14px;gap:12px}.avx-ic.lg{width:46px;height:46px}.avx-grid{grid-template-columns:1fr}.avx-card{padding:16px}}
@media (prefers-reduced-motion:reduce){.avx-card{transition:none}.avx-card:hover{transform:none}}
CSS
    . "</style>\n";
}, 160);
