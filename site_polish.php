/**
 * Avoltium site polish: small site-wide fixes (switch off to undo all of them).
 *  - Article share buttons and the "next post" hover in graphite, not the
 *    theme's old blue (Arun: no blue).
 *  - Breadcrumbs dark enough to read on light pages (they failed contrast).
 *  - Links that are only a logo get a name ("Avoltium home") for screen readers.
 *  - Last blue bits in graphite: article sidebar line, category button layer,
 *    cookie banner Accept button, notification bell.
 *  - Inter and Manrope load without blocking the page.
 *  - Phones: the notification bell fades out while you read (scrolled down)
 *    so it never sits on top of text; it is back at the top of the page.
 */
add_action('wp_head', function () {
    ?>
<style id="av-polish">
body .td-social-sharing-button .td-social-but-icon,
body .td-ps-icon-bg .td-social-network .td-social-but-icon,
body .td-ps-dark-bg .td-social-network div { background-color: #15171A !important; }
body .td-ps-icon-arrow .td-social-but-icon:after { border-left-color: #15171A !important; }
body .td-ps-border-colored .td-social-but-text,
body .td-social-sharing-button .td-social-but-text,
body .td-social-sharing-button .td-social-handler { border-color: #15171A !important; }
body .td-social-sharing-button:hover .td-social-but-icon { background-color: #C8F04A !important; color: #15171A !important; }
body .tdb-next-post:hover a, body .tdb-next-post a:hover, body .tdb-prev-post a:hover { color: #15171A !important; }
body.single .vc_column_inner { border-top-color: #15171A !important; }
body .tdb-sibling-cat-bg { background-color: #15171A !important; border-color: #15171A !important; }
body .cookieadmin_accept_btn, body #cookieadmin_accept_button, body #cookieadmin_accept_modal_button { background-color: #15171A !important; border-color: #15171A !important; color: #F5F3EE !important; }
body prompticon3, body .webpushr-toggle-bell-popup { background-color: #15171A !important; }
body:not(.tag) a.entry-crumb, body:not(.tag) .td-bred-no-url-last, body:not(.tag) .td-bread-sep { color: #5F6368 !important; }
@media (max-width: 767px) {
  body prompticon3, body .webpushr-toggle-bell-popup { transform: scale(.82); transform-origin: bottom left; transition: opacity .25s; }
  body.av-reading prompticon3, body.av-reading .webpushr-toggle-bell-popup { opacity: 0 !important; pointer-events: none !important; }
}
</style>
    <?php
}, 160);

add_action('wp_footer', function () {
    ?>
<script id="av-polish-js">
document.querySelectorAll('a[href]').forEach(function (a) {
  if (a.getAttribute('aria-label') || a.textContent.trim()) { return; }
  var img = a.querySelector('img[alt]');
  if (img && img.alt.trim()) { return; }
  if (/^https?:\/\/(www\.)?avoltium\.in\/?$/.test(a.getAttribute('href'))) { a.setAttribute('aria-label', 'Avoltium home'); }
});
(function () {
  var on = false;
  function check() { var r = window.scrollY > 200; if (r !== on) { on = r; document.body.classList.toggle('av-reading', r); } }
  window.addEventListener('scroll', check, { passive: true }); check();
})();
</script>
    <?php
}, 99);

/* Inter and Manrope without blocking the first paint (they used to come in through a
   CSS @import, which holds the whole page until Google's stylesheet arrives). */
add_action('wp_head', function () {
    $f = 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=optional';
    echo '<link rel="preconnect" href="https://fonts.googleapis.com">' . "\n";
    echo '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>' . "\n";
    echo '<link rel="stylesheet" id="av-fonts-async" href="' . esc_url($f) . '" media="print" onload="this.media=\'all\'">' . "\n";
    echo '<noscript><link rel="stylesheet" href="' . esc_url($f) . '"></noscript>' . "\n";
}, 1);

