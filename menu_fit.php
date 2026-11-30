// Laptops (1100-1439 px): the header menu wrapped "Contact" onto a second line
// (audit, 1 Dec 2026). Narrower spacing between items keeps it on one line.
// Undo: switch off this snippet.
add_action( 'wp_head', function () {
    echo '<style id="av-menu-fit">@media (min-width:1100px) and (max-width:1439px){'
       . '.td-header-desktop-wrap .tdb-menu{flex-wrap:nowrap!important;white-space:nowrap}'
       . '.td-header-desktop-wrap .tdb-menu>li>a{padding-left:12px!important;padding-right:12px!important}'
       . '.td-header-desktop-wrap .tdb-menu>li{margin-left:0!important;margin-right:0!important}'
       . '}</style>';
}, 120 );
