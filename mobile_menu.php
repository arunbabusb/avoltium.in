// Avoltium phone menu v2: solid graphite panel, search box, four quick shortcuts, big rows, contact button.
// CSS + a tiny script that adds the search box, shortcuts and buttons. No theme files touched.
$av_menu_live = true;
add_action('wp_head', function () use ($av_menu_live) {
    if (!$av_menu_live && !isset($_GET['menu_preview'])) { return; }
    echo <<<'AVMENUCSS'
<style id="av-mobile-menu">
#td-mobile-nav,.td-menu-background,.td-mobile-container{background:#0f1a14 !important;background-image:none !important}
.td-mobile-container{padding-bottom:40px}
.td-mobile-container .td-menu-socials-wrap{padding:14px 18px !important;border-bottom:1px solid rgba(255,255,255,.14);display:flex;align-items:center;justify-content:space-between}
.td-mobile-container .td-menu-socials-wrap::before{content:"AVOLTIUM";font:800 15px/1 "Manrope","Inter",sans-serif;letter-spacing:.14em;color:#84cc16}
.td-mobile-container .td-mobile-close span,.td-mobile-container .td-icon-close-mobile{color:#fff !important;font-size:20px}
.av-mm-top{padding:16px 16px 6px}
.av-mm-search{display:flex;gap:8px;margin:0 0 14px}
.av-mm-search input{flex:1;min-width:0;height:48px;padding:0 14px;border-radius:10px;border:1px solid rgba(255,255,255,.2);background:rgba(255,255,255,.08);color:#fff;font-size:16px}
.av-mm-search input::placeholder{color:#a9b8aa}
.av-mm-search button{height:48px;padding:0 18px;border:0;border-radius:10px;background:#84cc16;color:#0f1a14;font-weight:800;font-size:16px}
.av-mm-tiles{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.av-mm-tiles a{display:flex;align-items:center;justify-content:center;text-align:center;min-height:52px;padding:8px 10px;border-radius:10px;background:rgba(132,204,22,.14);border:1px solid rgba(132,204,22,.35);color:#e9f5d3 !important;font-weight:700;font-size:15px;text-decoration:none}
.av-mm-tiles a:active{background:rgba(132,204,22,.3)}
.td-mobile-content .td-mobile-main-menu{margin-top:10px}
.td-mobile-content .td-mobile-main-menu > li{border-bottom:1px solid rgba(255,255,255,.1)}
.td-mobile-content .td-mobile-main-menu > li > a{display:flex !important;align-items:center;justify-content:space-between;color:#fff !important;font-size:19px !important;font-weight:700 !important;padding:17px 20px !important;text-transform:none !important}
.td-mobile-content .td-mobile-main-menu > li > a:active,.td-mobile-content .td-mobile-main-menu > li > a:hover{background:rgba(132,204,22,.12) !important;color:#84cc16 !important}
.td-mobile-content .td-mobile-main-menu .td-element-after{color:#84cc16 !important;font-size:15px;position:static !important;margin:0 !important}
.td-mobile-content .sub-menu{background:rgba(255,255,255,.05) !important;border-left:3px solid #84cc16;margin:0 0 6px 20px}
.td-mobile-content .sub-menu a{color:#d5ddd3 !important;font-size:16px !important;font-weight:600 !important;padding:13px 18px !important;text-transform:none !important;border:0 !important}
.td-mobile-content .sub-menu a:active,.td-mobile-content .sub-menu a:hover{color:#84cc16 !important}
.av-mm-bottom{display:flex;gap:10px;padding:18px 16px 8px}
.av-mm-cta{flex:1;display:flex;align-items:center;justify-content:center;min-height:52px;border-radius:10px;background:#84cc16;color:#0f1a14 !important;font-weight:800;font-size:17px;text-decoration:none}
.av-mm-in{display:flex;align-items:center;justify-content:center;min-height:52px;padding:0 18px;border-radius:10px;border:1px solid rgba(255,255,255,.3);color:#fff !important;font-weight:700;font-size:16px;text-decoration:none}
</style>
AVMENUCSS;
}, 200);
add_action('wp_footer', function () use ($av_menu_live) {
    if (!$av_menu_live && !isset($_GET['menu_preview'])) { return; }
    echo <<<'AVMENUJS'
<script id="av-mobile-menu-js">
(function(){function init(){var c=document.querySelector('.td-mobile-content');if(!c||c.querySelector('.av-mm-top'))return;
var t=document.createElement('div');t.className='av-mm-top';
t.innerHTML='<form class="av-mm-search" role="search" method="get" action="/"><input type="search" name="s" placeholder="Search guides and courses" aria-label="Search"><button type="submit">Go</button></form><div class="av-mm-tiles"><a href="/learning-paths/">Learning paths</a><a href="/ai-courses/">Free AI courses</a><a href="https://techjobs360.com/" target="_blank" rel="noopener">Engineering jobs</a><a href="/calculators/">Calculators</a></div>';
c.insertBefore(t,c.firstChild);
var b=document.createElement('div');b.className='av-mm-bottom';
b.innerHTML='<a class="av-mm-cta" href="/contact/">Talk to an engineer</a><a class="av-mm-in" href="https://www.linkedin.com/company/avoltium" target="_blank" rel="noopener">LinkedIn</a>';
c.appendChild(b);}
if(document.readyState!=='loading'){init();}else{document.addEventListener('DOMContentLoaded',init);}})();
</script>
AVMENUJS;
}, 200);
