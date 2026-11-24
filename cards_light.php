/**
 * Avoltium card pictures: on phones the title moves under the picture, so
 * the photo is not darkened or covered. Laptop cards are unchanged.
 * Also tidies post lists (one-column summary, ink titles, full width on phones).
 * Switch this snippet off to restore the old dark cards.
 */
add_action('wp_head', function () {
    if (isset($_GET['av_cards_off'])) { return; }
    ?>
<style id="av-cards">
/* Post lists on category, tag, author and date pages: one-column summary, ink titles */
body .tdb_loop .td-excerpt { -webkit-column-count: 1 !important; column-count: 1 !important; }
body .tdb_loop .entry-title a { color: #15171A !important; }
/* All screens: title always above the picture's shade */
body .td-big-grid-flex .td-module-container .td-module-meta-info,
body .td_module_flex_2 .td-module-container .td-module-meta-info { z-index: 2 !important; }
@media (max-width: 767px) {
  /* Phone: post lists use the full width */
  body .tdb_loop .td_block_inner { margin-left: 0 !important; margin-right: 0 !important; }
  body .tdb_loop .tdb_module_loop { padding-left: 0 !important; padding-right: 0 !important; }
  /* Phone: picture fully clear, title on white underneath */
  body .td-big-grid-flex .td-module-container .td-image-wrap:before,
  body .td_module_flex_2 .td-module-thumb a::after { background: none !important; }
  body .td-big-grid-flex .td-module-container .td-module-meta-info,
  body .td_module_flex_2 .td-module-container .td-module-meta-info {
    position: static !important; pointer-events: auto !important; background: #fff !important;
    padding: 12px 16px 20px !important; text-shadow: none !important; transform: none !important;
  }
  body .td-big-grid-flex .td-module-container .td-module-meta-info .entry-title,
  body .td-big-grid-flex .td-module-container .td-module-meta-info .entry-title a,
  body .td_module_flex_2 .td-module-container .td-module-meta-info .entry-title a {
    color: #15171A !important; font-size: 19px !important; line-height: 1.3 !important; text-shadow: none !important;
  }
  body .td-big-grid-flex .td-module-container .td-module-meta-info *,
  body .td_module_flex_2 .td-module-container .td-module-meta-info * { text-shadow: none !important; }
  body .td-big-grid-flex .td-module-container .td-module-meta-info .td-excerpt,
  body .td-big-grid-flex .td-module-container .td-module-meta-info .td-post-date,
  body .td_module_flex_2 .td-module-container .td-module-meta-info .td-excerpt,
  body .td_module_flex_2 .td-module-container .td-module-meta-info .td-post-date { color: #55595F !important; }
  body .td-big-grid-flex .td-module-container .td-image-container { border-radius: 10px; overflow: hidden; }
  body .td-big-grid-flex .td-big-grid-flex-post { margin-bottom: 8px !important; }
}
</style>
    <?php
}, 150);
