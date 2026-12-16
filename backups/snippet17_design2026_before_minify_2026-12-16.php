add_action('wp_head', function () { ?>
<style id="av-design-2026">
/* Inter and Manrope now load from a non-blocking link (Avoltium site polish). */
/* ==========================================================================
   avoltium.in — reading comfort and the provenance block
   Deployed as a Code Snippet ("Avoltium Readability & Contrast") on wp_head.

   Deploy note: WordPress exposes no REST route for Additional CSS —
   custom_css is not a field on /wp/v2/settings and a POST there is silently
   discarded with a 200 — so this ships through the Code Snippets REST API.

   Scope: typography and the provenance block only. Nothing here changes what
   any article says.
   ========================================================================== */

/* --------------------------------------------------------------------------
   0. The typeface itself

   Every complaint that the type "is not clear" traced back here rather than to
   sizes or colours. The theme sets body copy to
   `var(--td_default_google_font_1, 'Open Sans', ...)` and then serves Open Sans
   from three @font-face rules that LiteSpeed's Google-Fonts rewriting left in
   this state (in wp-content/litespeed/css/, from the theme's own font CSS):

       @font-face{font-family:'Open Sans';font-style:normal;font-weight:400;
                  src:url(...opensans/v44/...ttf) format('truetype')}
       ... the same again at 600 and at 700.

   Three things are wrong with that set, and each one is visible on the page:

   1. There is no italic face at all. Nothing in those three rules has
      font-style:italic, so every <em> and <i> — and the theme uses italics for
      figure captions and pull quotes — is drawn by the browser slanting the
      upright face by algorithm. Synthetic oblique smears the vertical stems
      and spaces the letters wrong. This is the effect that reads most directly
      as "blurry".

   2. There is no font-display. The default is `auto`, which every browser
      treats as `block`: up to three seconds of *invisible* text while a
      third-party font downloads, then a swap that reflows the paragraph. On a
      slow connection the article's opening simply is not there, and then jumps.

   3. The theme asks for weight 500 in 82 rules and for 300, 800 and 900 in a
      few more, while only 400/600/700 exist. CSS font matching does not
      synthesise intermediate weights: it picks the nearest face, so every one
      of those 500s renders as plain 400 and the intended hierarchy flattens.

   The fix is to declare the faces properly. These are the *same* Open Sans
   v44, requested as the variable font rather than three static instances, so
   the whole 300-800 axis is real weight and the italics are the designed
   italics. Two woff2 files (48KB + 50KB, and the italic loads only if the page
   uses one) replace three 35KB TTFs, and woff2 is the compressed format the
   TTF endpoint was never meant to stand in for.

   Placement note: these must lose to nothing and beat the theme's set, and
   @font-face has no specificity — the last matching declaration wins. This
   stylesheet ships on wp_head at priority 99, after the theme's stylesheet
   links, so declaring the same family/style/weight here is what overrides it.
   The unicode-ranges are Google's own latin and latin-ext subsets; codepoints
   outside them (the theme's icon fonts are separate families) still fall
   through to the theme's faces, which is why those are left in place.
   -------------------------------------------------------------------------- */
@font-face {
    font-family: 'Open Sans';
    font-style: normal;
    font-weight: 300 800;
    font-stretch: 100%;
    font-display: swap;
    src: url(https://fonts.gstatic.com/s/opensans/v44/memvYaGs126MiZpBA-UvWbX2vVnXBbObj2OVTS-muw.woff2) format('woff2');
    unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
}
@font-face {
    font-family: 'Open Sans';
    font-style: normal;
    font-weight: 300 800;
    font-stretch: 100%;
    font-display: swap;
    src: url(https://fonts.gstatic.com/s/opensans/v44/memvYaGs126MiZpBA-UvWbX2vVnXBbObj2OVTSGmu1aB.woff2) format('woff2');
    unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF;
}
/* The italics the theme never shipped. */
@font-face {
    font-family: 'Open Sans';
    font-style: italic;
    font-weight: 300 800;
    font-stretch: 100%;
    font-display: swap;
    src: url(https://fonts.gstatic.com/s/opensans/v44/memtYaGs126MiZpBA-UFUIcVXSCEkx2cmqvXlWqWuU6F.woff2) format('woff2');
    unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD;
}
@font-face {
    font-family: 'Open Sans';
    font-style: italic;
    font-weight: 300 800;
    font-stretch: 100%;
    font-display: swap;
    src: url(https://fonts.gstatic.com/s/opensans/v44/memtYaGs126MiZpBA-UFUIcVXSCEkx2cmqvXlWqWt06F15M.woff2) format('woff2');
    unicode-range: U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF;
}

/* Now that a real family is loading, name it on the reading column too. The
   theme reaches article body copy through per-block classes (.tdi_58 and
   friends) that carry no font-family, so a paragraph inherits whatever the
   nearest ancestor happened to set. Stating it here means the article text
   cannot end up in the browser's default sans while the headings around it
   are in Open Sans — a mismatch that reads as the page being half-styled.

   `font-synthesis: none` is the guard rail: if a face ever fails to load
   again, the browser must show the real fallback family rather than quietly
   faking bold and italic out of the regular weight. A visible fallback is
   diagnosable; a synthesised one is what hid this problem for so long.

   No -webkit-font-smoothing here on purpose. `antialiased` is a common
   reflex for "make text crisper" and does the opposite on macOS — it thins
   the stems and makes 18px body copy look washed out. */
html body .td-post-content,
html body .td-post-content p,
html body .td-post-content li,
html body .td-post-content td,
html body .td-post-content th,
html body .av-provenance {
    font-family: 'Open Sans', 'Segoe UI', system-ui, -apple-system, sans-serif;
    font-synthesis: none;
}

/* Numerals in a technical table should line up in their columns; Open Sans
   defaults to proportional figures, so a column of currents or efficiencies
   sits ragged. Tabular figures are a font feature, not a layout hack. */
.td-post-content table td,
.td-post-content table th {
    font-variant-numeric: tabular-nums;
    font-feature-settings: 'tnum' 1;
}

/* --------------------------------------------------------------------------
   1. Measure and rhythm
   A line of technical prose is hardest to track when it runs the full width
   of a desktop screen: the eye loses the line on the return sweep. 68
   characters is the usual comfortable maximum. Line height goes up too —
   these articles are dense with subscripts and units, which need the room.
   -------------------------------------------------------------------------- */
/* Specificity note: the theme emits per-block rules like
   `.tdi_58, .tdi_58 > p, .wp-block-column > p { font-size: 17px !important }`
   with a matching set at each breakpoint that scales body copy *down* to 15px
   below 1018px. The one that actually wins is `.tdi_58 .tdb-block-inner > p`
   — two classes, (0,2,1). An `html body .td-post-content p` prefix looks
   stronger but is only (0,1,3), and classes outrank elements, so it lost:
   measured 17/16/15px across breakpoints with the rule sitting right there in
   the cascade. Matching the theme's class depth is what fixes it. Sizes are px on purpose: rem inherits a root the theme is free to
   change, and the point here is a specific, verifiable size. */
html body .td-post-content .tdb-block-inner > p,
html body .td-post-content p,
html body .td-post-content > p,
html body .td_block_wrap p {
    max-width: 68ch;
    font-size: 18px !important;
    line-height: 1.8 !important;
    margin-bottom: 1.35em !important;
}

/* Headings need clear air above them, more than below, so a section reads as
   belonging to the heading that opens it rather than floating between two. */
.td-post-content h2,
.td-post-content h3 {
    line-height: 1.3 !important;
    margin-top: 2.1em !important;
    margin-bottom: 0.6em !important;
}
.td-post-content h2 { font-size: 1.6rem !important; }
.td-post-content h3 { font-size: 1.25rem !important; }

html body .td-post-content li {
    font-size: 17.5px !important;
    line-height: 1.75 !important;
    margin-bottom: 0.5em !important;
    max-width: 66ch;
}

/* Tables of figures are reference material — they are scanned, not read, so
   they get tighter leading and a header that stays distinguishable. */
.td-post-content table {
    font-size: 0.95rem !important;
    line-height: 1.5 !important;
    border-collapse: collapse !important;
    width: 100% !important;
    display: block;
    overflow-x: auto;          /* a wide figure table must not widen the page */
}
/* Header cells: never repaint the background without also setting the text.
   This rule used to be `background: #f1f5f9 !important` with no colour, and it
   made every table header on the site unreadable. Articles emit their own
   header row inline — <tr style="background-color:#0056b3; color:#fff"> — so
   the white text kept inheriting from the row while the !important background
   painted the cell near-white underneath it. White on #f1f5f9 is 1.1:1: the
   AST protocol table on the electrolyzer degradation article had a header that
   simply was not there.

   So the cell background goes transparent and the pair of colours is set
   together on the row. Neither declaration is !important, which lets an
   article's inline header styling win — the blue header was always legible,
   and there was no reason to override it — while a table that arrives with no
   styling of its own still gets a readable one. */
.td-post-content table th {
    background: transparent !important;
    text-align: left !important;
    font-weight: 700 !important;
}
.td-post-content table thead tr {
    background-color: #f1f5f9;
    color: #0f172a;
}
.td-post-content table th,
.td-post-content table td {
    border: 1px solid #e2e8f0 !important;
    padding: 8px 11px !important;
}

/* --------------------------------------------------------------------------
   2. The opening summary
   Every article opens with a bordered "Engineering Insight" panel written as
   inline styles. Give it real presence so a reader who only reads one thing
   reads the right one.
   -------------------------------------------------------------------------- */
.td-post-content > div[style*="border-left"] {
    background: #f8fafc !important;
    border-left: 4px solid #0a6694 !important;
    border-radius: 0 8px 8px 0 !important;
    padding: 18px 20px !important;
    margin: 0 0 28px !important;
    font-size: 1.05rem !important;
    line-height: 1.7 !important;
    max-width: 68ch;
}

/* --------------------------------------------------------------------------
   3. Provenance block — byline, disclosure, further reading
   -------------------------------------------------------------------------- */
.av-provenance {
    margin: 44px 0 8px;
    padding: 22px 24px;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    background: #fbfcfd;
    max-width: 68ch;
}
.av-provenance h2 {
    font-size: 1.05rem !important;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #64748b !important;
    margin: 0 0 14px !important;
}
.av-provenance h3 {
    font-size: 0.95rem !important;
    margin: 18px 0 4px !important;
    color: #0f172a !important;
}
.av-byline { margin: 0 0 12px !important; font-size: 1rem !important; }
.av-reviewed { color: #64748b; font-size: 0.9rem; }
.av-disclosure {
    margin: 0 !important;
    font-size: 0.94rem !important;
    line-height: 1.65 !important;
    color: #475569 !important;
}
.av-fr-note {
    margin: 0 0 6px !important;
    font-size: 0.86rem !important;
    color: #64748b !important;
}
.av-further-reading { margin: 0 !important; padding-left: 1.15em !important; }
.av-further-reading li { font-size: 0.94rem !important; margin-bottom: 0.35em !important; }
.av-further-reading a { color: #0a6694 !important; }

/* Licence credit under a CC-licensed photograph. */
.image-credit {
    font-size: 0.84rem !important;
    color: #64748b !important;
    margin: 6px 0 22px !important;
    line-height: 1.5 !important;
}
.image-credit a { color: #0a6694 !important; }

/* --------------------------------------------------------------------------
   4. Mobile
   The measure cap is a desktop problem; on a phone the viewport already is
   the measure, so it only gets in the way.
   -------------------------------------------------------------------------- */
@media (max-width: 767px) {
    .td-post-content p,
    .td-post-content li,
    .av-provenance,
    .td-post-content > div[style*="border-left"] { max-width: none; }

    html body .td-post-content .tdb-block-inner > p,
    html body .td-post-content p,
    html body .td-post-content > p {
        font-size: 17.5px !important;
        line-height: 1.78 !important;
    }
    html body .td-post-content li { font-size: 17px !important; }
    .td-post-content h2 { font-size: 1.35rem !important; margin-top: 1.7em !important; }
    .td-post-content h3 { font-size: 1.12rem !important; }
    .av-provenance { padding: 18px 16px; }

    /* A four-column table on a 390px phone gives each column about 90px, which
       wraps technical prose one or two words to the line and turns a three-row
       table into a screenful. The table already scrolls (`overflow-x: auto`
       above), but it never had anything to scroll: the cells wrapped down
       instead of pushing the table wide, so the reader got the crushed columns
       and none of the scrolling.

       A minimum column width fixes both. Four columns at 132px exceed any
       phone viewport, so the intrinsic width finally overflows the block and
       the horizontal scroll engages — and because this stays one table rather
       than a thead/tbody split, the header stays aligned over its column. */
    .td-post-content table th,
    .td-post-content table td {
        min-width: 132px;
        padding: 7px 9px !important;
    }
    .td-post-content table { font-size: 0.9rem !important; }
}

/* Respect a reader who has asked for less motion; nothing here animates, but
   the theme's image transitions do. */
@media (prefers-reduced-motion: reduce) {
    .td-post-content * { transition: none !important; animation: none !important; }
}

/* --------------------------------------------------------------------------
   5. Colour — contrast against the theme's light grey body text
   Newspaper sets body copy around #666 on white, which is roughly 5.7:1. That
   passes AA for body size but is tiring over a 2,000-word technical read, and
   it fails AA for the small print. These tokens lift the main text to near
   12:1 and keep every secondary shade at or above 4.5:1 on white.
   -------------------------------------------------------------------------- */
.td-post-content,
.td-post-content p,
.td-post-content li,
.td-post-content td { color: #1c222b !important; }

.td-post-content h1,
.td-post-content h2,
.td-post-content h3,
.td-post-content h4 { color: #0f172a !important; }

.td-post-content strong,
.td-post-content b { color: #0f172a !important; }

/* Links: underlined in body copy so they are not carried by colour alone,
   which is the WCAG 1.4.1 requirement and also just easier to spot. */
.td-post-content p a,
.td-post-content li a {
    color: #0a5c86 !important;
    text-decoration: underline !important;
    text-underline-offset: 2px;
}
.td-post-content p a:hover,
.td-post-content li a:hover { color: #073f5c !important; }

/* Secondary text — captions, credits, notes. #5a6675 is 5.9:1 on white;
   the theme's #999 would be 2.8:1 and fails at any size. */
.image-credit,
.av-reviewed,
.av-fr-note,
.av-disclosure,
.td-post-content figcaption { color: #5a6675 !important; }

/* There is no dark-mode block here any more, and there must not be one.

   This file used to carry a `@media (prefers-color-scheme: dark)` rule that
   repainted body copy to #e6eaf0, under a comment claiming "the theme ships
   its own dark handling". It does not. Grepping every stylesheet the site
   actually serves — the five compiled files under wp-content/litespeed/css/ —
   finds `prefers-color-scheme` exactly zero times. The only occurrence
   anywhere in the delivered page was the one in this stylesheet.

   So for every reader whose operating system is set to dark, the theme kept
   its white background and this file turned the text on top of it near-white.
   Body copy on the articles was white on white. Invisible.

   The rule's own selector list is why the symptom looked like a font problem
   rather than a blank page: it named .td-post-content, p and li, and left
   headings and <strong> out. Those kept their #0f172a and stayed perfectly
   readable, so an article rendered as a set of visible headings and bold
   run-in labels with nothing legible between them.

   The same shape of failure appears from the other direction under Chrome's
   "Auto Dark Mode for Web Contents" and under the dark-mode extensions: those
   darken the background without setting prefers-color-scheme, so this block
   does not fire, and the page ends up with #1c222b body text on a dark
   surface — headings and bold again surviving, body copy again gone.

   The honest fix for both is to stop half-theming a light-only site. The
   declaration below states what the site is, which is also what stops a
   browser deciding to invert it on the reader's behalf. If avoltium.in ever
   wants a real dark mode it belongs in the theme, where the backgrounds are,
   not in a contrast patch that can only reach the text. */
:root { color-scheme: only light; }

/* The theme steps body copy down to 15px between 768px and 1018px. Hold the
   line there too, or the tablet read is smaller than the phone read. */
@media (min-width: 768px) and (max-width: 1018px) {
    html body .td-post-content .tdb-block-inner > p,
    html body .td-post-content p,
    html body .td-post-content > p { font-size: 17.5px !important; }
    html body .td-post-content li { font-size: 17px !important; }
}

/* --------------------------------------------------------------------------
   6. The leftover theme demo ad banner — removed at source, not hidden here

   The Newspaper demo content shipped a "now available from your pocket"
   banner with App Store and Google Play badges, advertising an app that does
   not exist and linking to href="#". This section used to hide it with
   :has(). It no longer needs to, and the note it carried was wrong: it said
   to delete the spot in Newspaper -> Theme Panel -> Ad Spots.

   It was never a Theme Panel ad spot. Every slot in that panel is empty. It
   was a [td_block_ad_box spot_img_all="48"] element inside six tagDiv Cloud
   Templates — Single, Category, Author, Search, Date and Tag — which is why
   it appeared on articles and on every archive page. The block referenced the
   image by attachment id, so searching the database for the filename found
   only the two media rows and nothing that pointed at them.

   remove_demo_adspots.py strips the element from all six templates and can
   put them back from tdb_templates_backup.json. Hiding it in CSS still cost
   the reader the image download; deleting it does not.
   -------------------------------------------------------------------------- */

/* --------------------------------------------------------------------------
   9. Mobile layout (benchmark: Hydrogen Insight / trade-news mobile pattern)
   Single column, full-width 16:9 hero, readable 18px body, 44px tap targets,
   no horizontal scroll, scrollable tables, lighter sidebar.
   -------------------------------------------------------------------------- */
@media (max-width: 767px) {
    html, body { overflow-x: hidden !important; }
    .td-container, .tdc-row, .td-pb-row, .tdb-block-inner { max-width: 100% !important; }
    .td-post-content, .tdb_single_content { padding-left: 16px !important; padding-right: 16px !important; }

    /* Headline and meta */
    .tdb-title-text, h1.entry-title, .td-post-title h1 {
        font-size: 26px !important; line-height: 1.25 !important; letter-spacing: -0.01em;
    }
    .td-post-content h2 { font-size: 21px !important; line-height: 1.3 !important; margin: 28px 0 10px !important; }
    .td-post-content h3 { font-size: 18px !important; margin: 22px 0 8px !important; }

    /* Featured image: full-bleed 16:9, never a thin strip */
    .tdb_single_featured_image img, .td-post-featured-image img, .wp-post-image {
        width: 100% !important; height: auto !important; aspect-ratio: 16 / 9; object-fit: cover;
    }
    .td-post-content img { max-width: 100% !important; height: auto !important; }

    /* Tables scroll sideways instead of breaking the page */
    .td-post-content table { display: block; overflow-x: auto; -webkit-overflow-scrolling: touch; width: 100% !important; }

    /* Tap targets */
    .td-post-content a, .tdb-menu a, .td-mobile-content a, .av-next a { min-height: 44px; }
    .td-mobile-content .menu-item > a { padding: 12px 18px !important; font-size: 17px !important; }

    /* Calls to action: full width, clear */
    .av-next { padding: 16px !important; margin: 24px 0 !important; border-radius: 8px; }
    .av-next a[href*="consulting"], .av-next a[href*="contact"] {
        display: inline-block; padding: 10px 16px; background: #0b6e6e; color: #fff !important;
        border-radius: 6px; text-decoration: none; margin-top: 6px;
    }
    .av-next input[type="email"] { width: 100% !important; font-size: 16px !important; }

    /* Lists of posts: one card per row, image on top */
    .td_module_flex .td-module-container { flex-direction: column !important; }
    .td_module_flex .td-image-container { width: 100% !important; flex: none !important; }

    /* Duplicate "trending / most viewed" widgets add scroll without value on phones */
    .td_block_widget.td_block_popular_categories,
    .tdb_single_related + .td_block_wrap .td_block_trending_now { display: none !important; }
}

/* --------------------------------------------------------------------------
   10. Mobile header brand: logo + AVOLTIUM name always visible
   The theme's mobile header has a logo block but no mobile logo/text is set
   in the theme panel, so phones showed an empty blue bar. Draw the brand here.
   -------------------------------------------------------------------------- */
@media (max-width: 767px) {
    .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a,
    .tdb_mobile_header .tdb_header_logo .tdb-logo-a {
        display: flex !important; align-items: center; gap: 10px;
        min-height: 44px; text-decoration: none !important;
    }
    .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a > *,
    .tdb_mobile_header .tdb_header_logo .tdb-logo-a > * { display: none !important; }
    .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a::before,
    .tdb_mobile_header .tdb_header_logo .tdb-logo-a::before {
        content: ""; flex: 0 0 38px; width: 38px; height: 38px;
        background: #fff url("https://www.avoltium.in/wp-content/uploads/2026/03/cropped-logoseems_-removebg-preview-1-192x192.png") center / 32px no-repeat;
        border-radius: 8px;
    }
    .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a::after,
    .tdb_mobile_header .tdb_header_logo .tdb-logo-a::after {
        content: "AVOLTIUM\A Engineering the Green Future";
        white-space: pre; color: #fff; font-weight: 800; font-size: 20px;
        line-height: 1.15; letter-spacing: 0.06em;
    }
    .td-header-mobile-wrap .tdb_header_logo, .tdb_mobile_header .tdb_header_logo { display: block !important; visibility: visible !important; }
}

/* 11. Mobile header fine-tuning: brand hugs the left gutter, icons the right,
   compact 56px bar like benchmark trade-news headers. */
@media (max-width: 767px) {
    .td-header-mobile-wrap .tdc-row, .tdb_mobile_header .tdc-row { padding-top: 8px !important; padding-bottom: 8px !important; }
    .td-header-mobile-wrap .vc_column, .tdb_mobile_header .vc_column { padding-left: 16px !important; padding-right: 16px !important; }
    .td-header-mobile-wrap .tdb_header_logo, .tdb_mobile_header .tdb_header_logo { margin: 0 !important; text-align: left !important; }
    .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a, .tdb_mobile_header .tdb_header_logo .tdb-logo-a { justify-content: flex-start !important; gap: 8px; }
    .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a::after, .tdb_mobile_header .tdb_header_logo .tdb-logo-a::after { font-size: 17px; letter-spacing: 0.04em; }
    .td-header-mobile-wrap .tdb_mobile_search, .tdb_mobile_header .tdb_mobile_search { margin-right: 0 !important; }
    .tdb_mobile_horiz_menu { margin-top: 0 !important; }
}

/* --------------------------------------------------------------------------
   12. Remove leftover theme-demo clutter (all screen sizes)
   Live audit 8 Nov 2026: "9.2 C London" and New Delhi weather widgets,
   a Sign in / Join login box, and Instagram/LinkedIn/X icons that link to "#".
   Benchmark trade-news sites show none of these.
   -------------------------------------------------------------------------- */
.tdb_header_weather, .td-weather-top-widget, .td_block_weather, .td-weather-header,
.tdb_header_user, .td-header-user, .tdb-head-usr-log, .td-login-wrap, .td_block_login,
.td-social-icon-wrap a[href$="#"], .tdm-social-item-wrap a[href$="#"],
a.td-social-icon-wrap[href$="#"], .tdb_header_social_icons a[href$="#"],
.td_block_social_counter a[href$="#"] { display: none !important; }
/* Footer placeholder links (FAQ / Contact us pointing at "#") */
.td-footer-wrap a[href$="avoltium.in/#"], .tdb_footer_menu a[href$="#"] { display: none !important; }

/* ==========================================================================
   13. International brand system (Nov 2026)
   Benchmark: global engineering consultancies and trade publications
   (clean sans-serif, navy/teal palette, generous whitespace, quiet footer).
   Inter for text, Manrope for headings. Navy #0b1f33, teal #0b8a7a, blue #1d6fd6.
   ========================================================================== */
:root{--av-navy:#0b1f33;--av-navy2:#0b2d4d;--av-teal:#0b8a7a;--av-blue:#1d6fd6;--av-mut:#5b6b7a;--av-bg:#f4f7fa}
body, .td-post-content, .tdb_single_content, .td-module-meta-info, .td_block_wrap, input, textarea, select, button {
    font-family: "Inter", -apple-system, "Segoe UI", Roboto, Arial, sans-serif !important;
}
h1, h2, h3, h4, .entry-title, .td-module-title, .tdb-title-text, .td-block-title, .block-title,
.tdb-menu > li > a, .sf-menu > li > a, .tdb-logo-text-title {
    font-family: "Manrope", "Inter", Arial, sans-serif !important; letter-spacing: -0.01em;
}
.td-module-title a, .entry-title a { color: var(--av-navy) !important; }
.td-module-title a:hover, .entry-title a:hover, .td-post-content a { color: var(--av-blue) !important; }

/* Header: one calm navy bar, logo left, menu in sentence case */
.td-header-wrap, .tdc-header-wrap, .td-header-desktop-wrap .tdc-row:first-child {
    background: linear-gradient(90deg, var(--av-navy) 0%, var(--av-navy2) 60%, #0b4f5c 100%) !important;
}
.tdb-logo-text-title { font-weight: 800 !important; letter-spacing: 0.02em !important; color:#fff !important; }
.tdb-logo-text-tagline { color: #7fe0d2 !important; font-family: "Inter", sans-serif !important; letter-spacing: 0.08em !important; }
.tdb-menu > li > a, .sf-menu > li > a { text-transform: none !important; font-weight: 600 !important; font-size: 15px !important; }
.tdb-menu > li > a:hover, .sf-menu > li.current-menu-item > a { color: #7fe0d2 !important; }
.tdb-menu .sub-menu, .sf-menu .sub-menu { border-top: 3px solid var(--av-teal) !important; border-radius: 0 0 8px 8px; box-shadow: 0 12px 30px rgba(11,31,51,.12) !important; }
.tdb-menu .sub-menu a { font-family: "Inter", sans-serif !important; text-transform: none !important; }

/* Category labels and cards */
.td-post-category, .tdb-entry-category { background: var(--av-teal) !important; border-radius: 4px; text-transform: uppercase; letter-spacing: .06em; font-size: 10.5px !important; font-weight: 700 !important; }
.td-module-thumb img, .entry-thumb { border-radius: 10px; }
.td-block-title span, .block-title span, .td-block-title a { background: transparent !important; color: var(--av-navy) !important; border-bottom: 3px solid var(--av-teal); padding: 0 0 6px !important; font-weight: 800 !important; text-transform: none !important; font-size: 20px !important; }
.td-block-title, .block-title { border-bottom: 1px solid #e3e9ef !important; }

/* Footer: dark, quiet, structured */
.td-footer-wrap, .td-footer-template-wrap, .tdc-footer-wrap, .td-sub-footer-container {
    background: var(--av-navy) !important; color: #c9d6e2 !important;
}
.td-footer-wrap a, .td-footer-template-wrap a, .td-sub-footer-container a { color: #e6eef5 !important; }
.td-footer-wrap a:hover, .td-footer-template-wrap a:hover { color: #7fe0d2 !important; }
.td-sub-footer-container { border-top: 1px solid rgba(255,255,255,.08); font-size: 13px !important; }

/* Buttons site-wide */
.td-read-more a, .td_load_more, .tdb-s-btn, input[type=submit], .wp-block-button__link {
    background: var(--av-teal) !important; border-radius: 8px !important; color:#fff !important; font-weight: 700 !important; text-transform: none !important;
}

/* ==========================================================================
   14. Footer (Newspaper default footer: .td-footer-wrapper / .td-sub-footer-container)
   Screenshot 8 Nov: grey #222 background, ~10px text, empty "Editor picks"
   and "Follow us" columns, bare "©". Benchmark: navy, 14px text, clear columns.
   ========================================================================== */
.td-footer-wrapper, .td-footer-wrap, .td-footer-container, .td-sub-footer-container,
.td-footer-template-wrap, .td-footer-wrapper .td-container {
    background: #0b1f33 !important;
}
.td-sub-footer-container { background: #071629 !important; border-top: 1px solid rgba(255,255,255,.08); }
.td-footer-wrapper { padding-top: 48px !important; }
.td-footer-wrapper .block-title, .td-footer-wrapper .td-block-title,
.td-footer-wrapper .td-block-title span, .td-footer-wrapper .block-title span {
    font-family: "Manrope", "Inter", sans-serif !important; font-size: 15px !important;
    letter-spacing: .06em; text-transform: uppercase; color: #fff !important;
    border: 0 !important; background: none !important; padding: 0 0 8px !important;
}
.td-footer-wrapper .block-title, .td-footer-wrapper .td-block-title { border-bottom: 2px solid #0b8a7a !important; margin-bottom: 18px !important; }
.td-footer-wrapper, .td-footer-wrapper p, .td-footer-wrapper .footer-text-wrap,
.td-footer-wrapper .td-module-meta-info, .td-footer-wrapper li {
    font-family: "Inter", sans-serif !important; font-size: 14px !important; line-height: 1.65 !important; color: #c9d6e2 !important;
}
.td-footer-wrapper .entry-title, .td-footer-wrapper .td-module-title { font-size: 14.5px !important; line-height: 1.4 !important; font-weight: 600 !important; }
.td-footer-wrapper a, .td-footer-wrapper .td-module-title a { color: #e6eef5 !important; }
.td-footer-wrapper a:hover { color: #7fe0d2 !important; }
.td-footer-wrapper .td-post-date, .td-footer-wrapper time { color: #8fa3b5 !important; font-size: 12px !important; }
.td-footer-wrapper .td_block_popular_categories li a { display: flex; justify-content: space-between; padding: 4px 0; border-bottom: 1px solid rgba(255,255,255,.06); }
.td-footer-wrapper .td_block_popular_categories .td-cat-no { background: rgba(11,138,122,.25) !important; color: #7fe0d2 !important; border-radius: 10px; padding: 0 8px; font-size: 12px; }
.td-footer-wrapper .td-module-thumb img { border-radius: 6px; }
/* Logo readable on navy: white tile behind the dark logo */
.td-footer-wrapper .footer-logo-wrap img, .td-footer-wrapper .td-footer-logo img {
    background: #fff; border-radius: 12px; padding: 10px; max-width: 150px !important; height: auto !important;
}
/* Hide empty columns: a block with no posts, and the social column whose links were all "#" */
.td-footer-wrapper .td_block_wrap:has(.td_block_inner:empty),
.td-footer-wrapper .td_block_wrap:has(.td_block_inner:not(:has(*))),
.td-footer-wrapper .footer-social-wrap:not(:has(a:not([href$="#"]))),
.td-footer-wrapper .td-pb-span4:has(.footer-social-wrap):not(:has(a:not([href$="#"]))) { display: none !important; }
/* Sub-footer: menu in sentence case, copyright filled in */
.td-sub-footer-container, .td-sub-footer-container a, .td-sub-footer-menu a {
    font-family: "Inter", sans-serif !important; font-size: 13px !important; text-transform: none !important; color: #c9d6e2 !important; letter-spacing: 0 !important;
}
.td-sub-footer-container a:hover { color: #7fe0d2 !important; }
.td-sub-footer-copy { font-size: 0 !important; }
.td-sub-footer-copy::after { content: "© 2026 Avoltium · Independent Engineering & AI Consultancy"; font-size: 13px; color: #8fa3b5; }
@media (max-width: 767px) {
    .td-footer-wrapper { padding: 32px 16px 8px !important; }
    .td-footer-wrapper .td-pb-span4, .td-footer-wrapper .td-pb-span6 { width: 100% !important; margin-bottom: 24px; }
    .td-sub-footer-container { text-align: center; padding: 14px 16px !important; }
    .td-sub-footer-menu li { display: inline-block; margin: 4px 8px !important; }
}
/* 15. Front-page image tiles + site colour system */
/* Tiles: Newspaper big-grid modules (td_module_mx*, td-big-grid-post) */
.td-big-grid-post .entry-title a, .td-big-grid-post .td-module-title a,
[class*="td_module_mx"] .entry-title a, [class*="td_module_mx"] .td-module-title a,
[class*="big_grid"] .entry-title a, [class*="big-grid"] .entry-title a,
.td-meta-info-overlay .entry-title a, .td-image-gradient .entry-title a,
.td-module-meta-info-overlay .entry-title a {
    color: #ffffff !important;
    text-shadow: 0 2px 12px rgba(0,0,0,.6) !important;
    font-family: "Manrope", "Inter", sans-serif !important;
    font-weight: 800 !important;
    line-height: 1.25 !important;
}
.td-big-grid-post .entry-title, [class*="td_module_mx"] .entry-title,
[class*="big_grid"] .entry-title { font-size: clamp(18px, 1.6vw, 24px) !important; }
.td-big-grid-post .td-module-thumb, [class*="td_module_mx"] .td-module-thumb,
.td-big-grid-post .td-image-container, [class*="td_module_mx"] .td-image-container { position: relative; }
.td-big-grid-post .td-module-thumb::after, [class*="td_module_mx"] .td-module-thumb::after,
.td-big-grid-post .td-image-container::after, [class*="td_module_mx"] .td-image-container::after {
    content: ""; position: absolute; inset: 0; pointer-events: none; z-index: 1;
    background: linear-gradient(180deg, rgba(7,26,46,0) 30%, rgba(7,26,46,.88) 100%);
}
.td-big-grid-post .td-module-meta-info, [class*="td_module_mx"] .td-module-meta-info { z-index: 2 !important; }
.td-big-grid-post .td-post-date, [class*="td_module_mx"] .td-post-date,
.td-big-grid-post .td-post-author-name, [class*="td_module_mx"] .td-post-author-name { color: #d6e2ec !important; }

/* Colour system for normal (white-background) article lists */
body { color: #1f2d3a; }
.td_module_wrap .entry-title a, .td_module_flex .entry-title a { color: #0b1f33 !important; }
.td_module_wrap .entry-title a:hover, .td_module_flex .entry-title a:hover { color: #0b8a7a !important; }
.td-excerpt, .td-module-excerpt { color: #5b6b7a !important; font-size: 15px !important; line-height: 1.6 !important; }
.td-post-date, .td-post-author-name, .td-module-comments { color: #7a8a99 !important; font-size: 12.5px !important; }

/* "Latest" news ticker */
.td_block_trending_now .td-trending-now-title, .td-trending-now-title { background: #0b8a7a !important; }
.td-trending-now-display-area a { color: #0b1f33 !important; font-weight: 600 !important; }

@media (max-width: 767px) {
    .td-big-grid-post .entry-title, [class*="td_module_mx"] .entry-title { font-size: 19px !important; }
}	
/* 16. Fixes after live check (8 Nov) */
/* Footer post titles white (beat the navy list rule) */
.td-footer-wrapper .td_module_wrap .entry-title a,
.td-footer-wrapper .td_module_flex .entry-title a,
.td-footer-wrapper .entry-title a { color: #ffffff !important; font-size: 14px !important; font-weight: 600 !important; }
.td-footer-wrapper .td_module_wrap .entry-title a:hover { color: #7fe0d2 !important; }
/* Hide the empty footer columns */
.td-footer-wrapper .td_block_wrap:not(:has(.td_module_wrap)):not(:has(.td_block_popular_categories)):not(:has(li)):not(:has(p)):not(:has(img)) { display: none !important; }
.td-footer-wrapper .td-pb-span4:not(:has(.td_module_wrap)):not(:has(li)):not(:has(p)):not(:has(img)) { display: none !important; }
/* Article cards: soft border, rounded, gentle hover (no bright blue boxes) */
.td_module_flex, .td_module_wrap.td_module_flex {
    border: 1px solid #e3e9ef !important; border-radius: 12px !important; box-shadow: none !important;
    transition: box-shadow .2s ease, transform .2s ease;
}
.td_module_flex:hover { box-shadow: 0 10px 28px rgba(11,31,51,.10) !important; transform: translateY(-2px); }
.td_block_wrap [style*="border"] .td_module_flex { border-color: #e3e9ef !important; }
/* Small light-blue category boxes: readable text, calmer background */
.td_block_wrap .td-category-pos-above .td-post-category { font-size: 10.5px !important; }
.td_block_wrap .td_module_flex.td_module_column .entry-title { font-size: 14px !important; line-height: 1.4 !important; }
.td_block_wrap[class*="td_flex_block_"] .td-block-row { gap: 12px; }
/* "Read more" buttons: compact teal pills */
.td-read-more a, a.td-read-more { background: #0b8a7a !important; color: #fff !important; border-radius: 6px !important; padding: 6px 12px !important; font-size: 12.5px !important; text-transform: none !important; }	
/* 17. Header, menu and card fixes (live check 8 Nov) */
/* Header: navy like the footer */
.td-header-desktop-wrap, .td-header-desktop-wrap .tdc-row, .td-header-desktop-wrap .tdc-row-content-vert-center,
.td-header-mobile-wrap, .td-header-mobile-wrap .tdc-row, .tdc-header-wrap .tdc_zone {
    background: #0b1f33 !important; background-image: none !important;
}
.td-header-desktop-wrap .tdc-row:last-child, .td-header-desktop-wrap .tdb_header_menu { background: #0b2d4d !important; }
/* Logo: compact, left-aligned */
.td-header-desktop-wrap .tdb_header_logo { text-align: left !important; }
.td-header-desktop-wrap .tdb-logo-a { justify-content: flex-start !important; }
.td-header-desktop-wrap .tdb-logo-text-title { font-size: 40px !important; line-height: 1 !important; }
.td-header-desktop-wrap .tdb-logo-text-tagline { font-size: 12px !important; color: #7fe0d2 !important; }
.td-header-desktop-wrap .tdc-row:first-child { padding-top: 14px !important; padding-bottom: 14px !important; }
/* Menu: Title Case, clean */
.tdb-menu-item-text, .tdb-menu > li > a, .tdb-menu .tdb-menu-item-text, .td-mobile-content .menu-item a {
    text-transform: capitalize !important; font-family: "Manrope", "Inter", sans-serif !important; font-weight: 700 !important; letter-spacing: 0 !important;
}
/* Latest-article cards: remove bright blue borders */
.td_module_flex .td-module-container, [class*="td_flex_block"] .td-module-container,
[class*="td_flex_block"] .td_module_wrap {
    border: 1px solid #e3e9ef !important; border-radius: 12px !important; box-shadow: none !important; background: #fff;
}
[class*="td_flex_block"] .td_module_wrap:hover .td-module-container { box-shadow: 0 10px 28px rgba(11,31,51,.10) !important; }
[class*="td_flex_block"] .td-module-meta-info { padding: 12px 14px 16px !important; }
[class*="td_flex_block"] .entry-title { font-size: 16px !important; line-height: 1.35 !important; }
[class*="td_flex_block"] .td-excerpt { font-size: 14px !important; }
/* 19. Mobile header: logo centred, search icon on the right */
@media (max-width: 767px) {
    .td-header-mobile-wrap .tdc-row, .tdb_mobile_header .tdc-row { position: relative !important; }
    .td-header-mobile-wrap .vc_column, .tdb_mobile_header .vc_column { width: 100% !important; display: block !important; }
    .td-header-mobile-wrap .tdb_header_logo, .tdb_mobile_header .tdb_header_logo { text-align: center !important; }
    .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a, .tdb_mobile_header .tdb_header_logo .tdb-logo-a {
        justify-content: center !important; margin: 0 auto !important; padding: 0 48px !important;
    }
    .td-header-mobile-wrap .tdb_mobile_search, .tdb_mobile_header .tdb_mobile_search {
        position: absolute !important; right: 14px !important; top: 50% !important; transform: translateY(-50%) !important;
        margin: 0 !important; float: none !important; z-index: 5;
    }
}
/* 20. Mobile header final: compact bar, logo + AVOLTIUM centred, search right */
@media (max-width: 767px) {
    /* remove the empty blue strip above the header */
    .td-header-mobile-wrap .tdc-row:not(:has(.tdb_header_logo)):not(:has(.tdb_mobile_horiz_menu)),
    .td-header-mobile-wrap .tdc_zone > .tdc-row:empty { display: none !important; }
    .td-header-mobile-wrap, .td-header-mobile-wrap .tdc-row { background: #0b1f33 !important; background-image: none !important; }
    .td-header-mobile-wrap .tdc-row:has(.tdb_header_logo) { padding: 10px 0 !important; min-height: 60px; position: relative !important; }
    /* logo centred: icon + AVOLTIUM only (tagline dropped on phones, like benchmark sites) */
    .td-header-mobile-wrap .vc_column { width: 100% !important; display: block !important; }
    .td-header-mobile-wrap .tdb_header_logo { text-align: center !important; margin: 0 !important; }
    .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a { justify-content: center !important; margin: 0 auto !important; gap: 10px !important; padding: 0 56px !important; }
    .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a::before { flex: 0 0 36px !important; width: 36px !important; height: 36px !important; background-size: 30px !important; }
    .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a::after {
        content: "AVOLTIUM" !important; white-space: nowrap !important;
        font-family: "Manrope", "Inter", sans-serif !important; font-size: 22px !important; font-weight: 800 !important;
        letter-spacing: .06em !important; line-height: 1 !important; color: #fff !important;
    }
    /* search icon on the right */
    .td-header-mobile-wrap .tdb_mobile_search {
        position: absolute !important; right: 14px !important; left: auto !important; top: 50% !important;
        transform:												
/* 21. Mobile header order: menu left, logo centre, search right */
@media (max-width: 767px) {
    .td-header-mobile-wrap .tdc-row:has(.tdb_header_logo) .tdc-columns,
    .td-header-mobile-wrap .tdc-row:has(.tdb_header_logo) .vc_row,
    .td-header-mobile-wrap .tdc-row:has(.tdb_header_logo) > .vc_column_container,
    .td-header-mobile-wrap .tdc-row:has(.tdb_header_logo) {
        display: flex !important; align-items: center !important; flex-wrap: nowrap !important;
    }
    /* undo the earlier absolute positioning */
    .td-header-mobile-wrap .tdb_mobile_search, .td-header-mobile-wrap [class*="search"] {
        position: static !important; transform: none !important; float: none !important; margin: 0 !important;
    }
    /* column with the menu: left */
    .td-header-mobile-wrap .vc_column:has(.tdb_mobile_menu) { order: 1 !important; flex: 0 0 48px !important; width: 48px !important; }
    /* column with the logo: centre, takes the space */
    .td-header-mobile-wrap .vc_column:has(.tdb_header_logo) { order: 2 !important; flex: 1 1 auto !important; width: auto !important; }
    .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a { padding: 0 !important; }
    /* column with search: right */
    .td-header-mobile-wrap .vc_column:has([class*="search"]):not(:has(.tdb_header_logo)) {
        order: 3 !important; flex: 0 0 48px !important; width: 48px !important; text-align: right !important;
    }
    /* if search shares the menu's column, push just the icon to the far right */
    .td-header-mobile-wrap .vc_column:has(.tdb_mobile_menu):has([class*="search"]) {
        position: static !important;
    }
    .td-header-mobile-wrap .vc_column:has(.tdb_mobile_menu) [class*="search"] {
        position: absolute !important; right: 14px !important; top: 50% !important; transform: translateY(-50%) !important;
    }
}
/* 21b. Closes the unfinished section 20 rule above ("transform:" was cut off) */
; } }
/* 22. Mobile header: menu left, logo centre, search right */
@media (max-width: 767px) {
  .td-header-mobile-wrap .tdc-row:has(.tdb_header_logo) { position: relative !important; }
  .td-header-mobile-wrap .tdc-column:has(.tdb_mobile_menu) { position: static !important; flex: 0 0 0 !important; width: 0 !important; padding: 0 !important; }
  .td-header-mobile-wrap .tdc-column:has(.tdb_header_logo) { flex: 1 1 100% !important; width: 100% !important; }
  .td-header-mobile-wrap .tdb_header_logo { text-align: center !important; }
  .td-header-mobile-wrap .tdb_header_logo .tdb-logo-a { justify-content: center !important; margin: 0 auto !important; }
  .td-header-mobile-wrap .tdb_mobile_menu {
    position: absolute !important; left: 14px !important; top: 50% !important; transform: translateY(-50%) !important; z-index: 6;
  }
  .td-header-mobile-wrap .tdb_mobile_search {
    position: absolute !important; right: 14px !important; left: auto !important; top: 50% !important;
    transform: translateY(-50%) !important; margin: 0 !important; float: none !important; z-index: 6;
  }
}
	/* 23. Mobile review fixes (9 Nov) */
/* 23a. Titles printed on photos: white text, lighter top so the photo isn't dimmed */
.td_module_flex_2 .td-module-meta-info .entry-title a,
.td_module_flex_2 .td-module-meta-info .td-module-title a { color: #fff !important; }
.td_module_flex_2 .td-module-meta-info .td-excerpt,
.td_module_flex_2 .td-module-meta-info .td-post-date,
.td_module_flex_2 .td-module-meta-info .td-post-author-name a { color: rgba(255,255,255,.92) !important; }
.td_module_flex_2 .td-module-meta-info { text-shadow: 0 1px 3px rgba(0,0,0,.55); }
.td_module_flex_2 .td-module-thumb a::after { background: linear-gradient(to top, rgba(6,18,30,.94) 0%, rgba(6,18,30,.78) 40%, rgba(6,18,30,0) 78%) !important; }
@media (max-width: 767px) {
  .td_module_flex_2 .td-excerpt { display: -webkit-box !important; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
}
/* 23b. Sticky (scrolled) phone header: menu left, AVOLTIUM centre, search right */
@media (max-width: 767px) {
  .td-header-mobile-sticky-wrap .vc_row:has(.tdb_mobile_menu) { position: relative !important; min-height: 56px; }
  .td-header-mobile-sticky-wrap .tdc-column:has(.tdb_mobile_menu) { position: static !important; flex: 0 0 0 !important; width: 0 !important; padding: 0 !important; }
  .td-header-mobile-sticky-wrap .vc_row:has(.tdb_mobile_menu) > .tdc-column:not(:has(.tdb_mobile_menu)) { flex: 1 1 100% !important; width: 100% !important; display: flex !important; align-items: center; justify-content: center; gap: 10px; min-height: 56px; }
  .td-header-mobile-sticky-wrap .vc_row:has(.tdb_mobile_menu) > .tdc-column:not(:has(.tdb_mobile_menu))::before { content: ""; flex: 0 0 36px; width: 36px; height: 36px; border-radius: 8px; background: #fff url("https://www.avoltium.in/wp-content/uploads/2026/03/cropped-logoseems_-removebg-preview-1-192x192.png") center / 30px no-repeat; }
  .td-header-mobile-sticky-wrap .vc_row:has(.tdb_mobile_menu) > .tdc-column:not(:has(.tdb_mobile_menu))::after { content: "AVOLTIUM"; color: #fff; font: 800 22px/1 "Manrope", "Inter", sans-serif; letter-spacing: .06em; white-space: nowrap; }
  .td-header-mobile-sticky-wrap .tdb_mobile_menu { position: absolute !important; left: -6px !important; top: 50% !important; transform: translateY(-50%) !important; z-index: 6; }
  .td-header-mobile-sticky-wrap .tdb_mobile_search { position: absolute !important; right: -6px !important; left: auto !important; top: 50% !important; transform: translateY(-50%) !important; margin: 0 !important; float: none !important; z-index: 6; }
}
/* 23c. Phones: 16:9 photos instead of square crops */
@media (max-width: 767px) {
  .td_module_flex_1 .td-image-wrap { padding-bottom: 56.25% !important; }
}
/* 23d. Phones: cards with only a small (100/150px) thumbnail become a sharp thumbnail + title row */
@media (max-width: 767px) {
  .td_module_flex_1:has(.entry-thumb[data-img-url*="-150x"]) .td-module-container,
  .td_module_flex_1:has(.entry-thumb[data-img-url*="-100x"]) .td-module-container { display: flex !important; flex-direction: row !important; align-items: flex-start !important; gap: 12px; padding: 10px !important; }
  .td_module_flex_1:has(.entry-thumb[data-img-url*="-150x"]) .td-image-container,
  .td_module_flex_1:has(.entry-thumb[data-img-url*="-100x"]) .td-image-container { flex: 0 0 112px !important; width: 112px !important; max-width: 112px !important; margin: 0 !important; }
  .td_module_flex_1:has(.entry-thumb[data-img-url*="-150x"]) .td-image-wrap,
  .td_module_flex_1:has(.entry-thumb[data-img-url*="-100x"]) .td-image-wrap { padding-bottom: 70% !important; }
  .td_module_flex_1:has(.entry-thumb[data-img-url*="-150x"]) .td-module-meta-info,
  .td_module_flex_1:has(.entry-thumb[data-img-url*="-100x"]) .td-module-meta-info { flex: 1 1 auto !important; min-width: 0; padding: 0 !important; margin: 0 !important; }
  .td_module_flex_1:has(.entry-thumb[data-img-url*="-150x"]) .td-excerpt,
  .td_module_flex_1:has(.entry-thumb[data-img-url*="-100x"]) .td-excerpt { display: none !important; }
}
/* 23e. Remove the leftover theme demo ad ("Newspaper theme - Buy now") */
.td-a-rec:has(img[src*="reclama"]) { display: none !important; }
/* 23f. Water calculator: keep the form inside small screens */
@media (max-width: 768px) {
  #avo-water-wrapper .calc-grid { grid-template-columns: minmax(0, 1fr) !important; }
  #avo-water-wrapper .panel, #avo-water-wrapper .panel * { min-width: 0; max-width: 100%; }
}
/* 24. Desktop header: logo image and site title vertically centred, tagline on one line (Nov 2026) */
.td-header-desktop-wrap .tdb_header_logo .tdb-logo-a,
.td-header-desktop-wrap .tdb_header_logo .tdb-logo-a > h1,
.td-header-desktop-sticky-wrap .tdb_header_logo .tdb-logo-a,
.td-header-desktop-sticky-wrap .tdb_header_logo .tdb-logo-a > h1 { align-items: center !important; }
.td-header-desktop-wrap .tdb_header_logo .tdb-logo-text-wrap,
.td-header-desktop-sticky-wrap .tdb_header_logo .tdb-logo-text-wrap { align-items: flex-start !important; }
.td-header-desktop-wrap .tdb_header_logo .tdb-logo-text-tagline,
.td-header-desktop-sticky-wrap .tdb_header_logo .tdb-logo-text-tagline { white-space: nowrap !important; }
</style>
<?php }, 100);