// Avoltium phone menu: graphite panel, clear big rows, green accent. CSS only, no theme files touched.
// PREVIEW: shows only on URLs with ?menu_preview=1 until $av_menu_live is true (then every page).
$av_menu_live = false;
add_action('wp_head', function () use ($av_menu_live) {
    if (!$av_menu_live && !isset($_GET['menu_preview'])) { return; }
    echo <<<'AVMENUCSS'
<style id="av-mobile-menu">
.td-menu-background{background:#0f1a14 !important;background-image:none !important}
.td-mobile-container{background:transparent !important;padding-bottom:40px}
.td-mobile-container .td-menu-socials-wrap{padding:14px 18px !important;border-bottom:1px solid rgba(255,255,255,.14);display:flex;align-items:center;justify-content:space-between}
.td-mobile-container .td-menu-socials-wrap::before{content:"AVOLTIUM";font:800 15px/1 "Manrope","Inter",sans-serif;letter-spacing:.14em;color:#84cc16}
.td-mobile-container .td-mobile-close span,.td-mobile-container .td-icon-close-mobile{color:#fff !important;font-size:20px}
.td-mobile-content .td-mobile-main-menu > li{border-bottom:1px solid rgba(255,255,255,.1)}
.td-mobile-content .td-mobile-main-menu > li > a{display:flex !important;align-items:center;justify-content:space-between;color:#fff !important;font-size:19px !important;font-weight:700 !important;padding:17px 20px !important;text-transform:none !important}
.td-mobile-content .td-mobile-main-menu > li > a:active,.td-mobile-content .td-mobile-main-menu > li > a:hover{background:rgba(132,204,22,.12) !important;color:#84cc16 !important}
.td-mobile-content .td-mobile-main-menu .td-element-after{color:#84cc16 !important;font-size:15px;position:static !important;margin:0 !important}
.td-mobile-content .sub-menu{background:rgba(255,255,255,.05) !important;border-left:3px solid #84cc16;margin:0 0 6px 20px}
.td-mobile-content .sub-menu a{color:#d5ddd3 !important;font-size:16px !important;font-weight:600 !important;padding:13px 18px !important;text-transform:none !important;border:0 !important}
.td-mobile-content .sub-menu a:active,.td-mobile-content .sub-menu a:hover{color:#84cc16 !important}
</style>
AVMENUCSS;
}, 200);
