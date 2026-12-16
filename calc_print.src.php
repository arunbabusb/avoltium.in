/**
 * Avoltium calculators: Save as PDF, Print and Copy link with my inputs.
 *
 * Adds three buttons to each calculator and a plain A4 print sheet (Arial,
 * black text, grey D9D9D9 table headers) built from the page's own inputs,
 * results, step-by-step working and standards. Reads the page only; no
 * calculator maths is touched. Switched on page by page through AVP_LIVE.
 * Deactivate this snippet to remove the buttons; nothing else changes.
 */
if (!defined('AVP_LIVE')) {
    define('AVP_LIVE', 'pump-power-calculator,npsh-calculator,pump-affinity-laws-calculator,pipe-pressure-drop-calculator,valve-cv-calculator,pressure-head-converter,tank-volume-calculator,ro-recovery-calculator,hydrogen-storage-calculator,hydrogen-unit-converter,electrolyzer-calculator,water-consumption-treatment-calculator,lcoh-calculator');
}

add_action('wp_footer', function () {
    if (!is_page()) { return; }
    $slug = get_post_field('post_name', get_queried_object_id());
    $live = array_map('trim', explode(',', AVP_LIVE));
    if (!in_array($slug, $live, true)) { return; }
    echo '<style id="avp-css">' . <<<'CSS'
.avp-wrap{margin:0 0 18px}
.avp-bar{display:flex;flex-wrap:wrap;gap:8px}
.avp-btn{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 16px;border-radius:9px;border:1px solid #4A5058;background:transparent;color:#F5F3EE;font:600 14px Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;cursor:pointer;line-height:1}
.avp-btn:hover{border-color:#C8F04A}
.avp-btn:focus-visible{outline:2px solid #C8F04A;outline-offset:2px}
.avp-btn.avp-main{background:#C8F04A;border-color:#C8F04A;color:#15171A}
.avp-btn.avp-main:hover{background:#B8E23A}
.avp-btn svg{flex:none}
.avp-hint{margin:8px 0 0!important;font-size:13px;color:#B9BEC4;min-height:0}
.avp-hint:empty{display:none}
#avp-sheet{display:none}
@media print{
@page{size:A4;margin:0}
html.avp-printing body>*:not(#avp-sheet){display:none!important}
ins.adsbygoogle,.adsbygoogle,.google-auto-placed,.adsbygoogle-noablate,iframe[id^="aswift"],iframe[id^="google_ads"],iframe[src*="googlesyndication"],div[id^="google_ads"],#google_vignette{display:none!important}
html.avp-printing{background:#fff!important}
html.avp-printing body{background:#fff!important;margin:0!important;padding:0!important}
html.avp-printing #avp-sheet{display:block!important}
html.avp-printing #avp-sheet{width:auto!important;max-width:none!important;margin:0!important;float:none!important}
html.avp-printing #avp-sheet,html.avp-printing #avp-sheet *{visibility:visible!important}
#avp-sheet{padding:14mm;-webkit-box-decoration-break:clone;box-decoration-break:clone;font-family:Arial,Helvetica,sans-serif;color:#000;font-size:10.5pt;line-height:1.4;background:#fff}
#avp-sheet *{color:#000!important;background:transparent;box-shadow:none!important}
#avp-sheet .avp-head{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;border-bottom:1.5pt solid #000;padding:0 0 6pt;margin:0 0 8pt}
#avp-sheet .avp-k{margin:0;font-size:8.5pt;letter-spacing:.08em}
#avp-sheet h1{margin:2pt 0 0;font:700 15pt Arial,Helvetica,sans-serif}
#avp-sheet .avp-meta{text-align:right;font-size:8.5pt;white-space:nowrap}
#avp-sheet .avp-lead{margin:0 0 8pt;font-size:9pt}
#avp-sheet h2{margin:12pt 0 4pt;font:700 11pt Arial,Helvetica,sans-serif;break-after:avoid;page-break-after:avoid}
#avp-sheet table{width:100%;border-collapse:collapse;margin:0 0 4pt}
#avp-sheet th{background:#D9D9D9!important;-webkit-print-color-adjust:exact;print-color-adjust:exact;border:.75pt solid #000;padding:3pt 5pt;text-align:left;font-weight:700}
#avp-sheet td{border:.75pt solid #000;padding:3pt 5pt;vertical-align:top;white-space:pre-line}
#avp-sheet tr{break-inside:avoid;page-break-inside:avoid}
#avp-sheet ol,#avp-sheet ul{margin:0 0 4pt;padding-left:16pt}
#avp-sheet li{margin:0 0 2pt}
#avp-sheet .avp-foot{display:flex;justify-content:space-between;gap:12px;border-top:.75pt solid #000;margin:14pt 0 0;padding:5pt 0 0;font-size:8pt}
}
CSS
    . "</style>\n<script id=\"avp-js\">\n" . <<<'JS'
__PRINT_JS__
JS
    . "\n</script>\n";
}, 60);
