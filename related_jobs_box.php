// "Jobs for you" box at the end of the learning-path pages: live jobs from TechJobs360.
// Mechanical path -> mechanical/process engineering jobs; AI pages -> remote AI jobs.
// Cached 1 hour (same cache as the home page). If TechJobs360 cannot be reached, nothing is shown.
if (!function_exists('av_rel_jobs_fetch')) {
    function av_rel_jobs_fetch($slugs, $key) {
        $c = get_transient($key);
        if (is_array($c)) { return $c; }
        $out = array('link' => '', 'jobs' => array());
        $base = 'https://techjobs360.com/wp-json/wp/v2/';
        $r = wp_remote_get($base . 'job-categories?slug=' . $slugs . '&_fields=id,link', array('timeout' => 6));
        $cat = (!is_wp_error($r) && 200 === wp_remote_retrieve_response_code($r)) ? json_decode(wp_remote_retrieve_body($r), true) : null;
        if (is_array($cat) && !empty($cat[0]['id'])) {
            $ids = array();
            foreach ($cat as $cc) { $ids[] = (int) $cc['id']; }
            $out['link'] = isset($cat[0]['link']) ? $cat[0]['link'] : '';
            $r = wp_remote_get($base . 'job-listings?job-categories=' . implode(',', $ids) . '&per_page=6&_embed=wp:featuredmedia&_fields=id,link,title,date,_embedded', array('timeout' => 8));
            $rows = (!is_wp_error($r) && 200 === wp_remote_retrieve_response_code($r)) ? json_decode(wp_remote_retrieve_body($r), true) : null;
            if (is_array($rows)) {
                foreach ($rows as $j) {
                    $t = html_entity_decode(wp_strip_all_tags(isset($j['title']['rendered']) ? $j['title']['rendered'] : ''), ENT_QUOTES, 'UTF-8');
                    $co = '';
                    if (false !== ($i = strripos($t, ' at '))) { $co = trim(substr($t, $i + 4)); $t = trim(substr($t, 0, $i)); }
                    $img = isset($j['_embedded']['wp:featuredmedia'][0]['source_url']) ? $j['_embedded']['wp:featuredmedia'][0]['source_url'] : '';
                    if ($t && !empty($j['link'])) { $out['jobs'][] = array('t' => $t, 'co' => $co, 'img' => $img, 'url' => $j['link']); }
                }
            }
        }
        set_transient($key, $out, $out['jobs'] ? HOUR_IN_SECONDS : 10 * MINUTE_IN_SECONDS);
        return $out;
    }
}
add_filter('the_content', function ($content) {
    if (!is_page() || !in_the_loop() || !is_main_query()) { return $content; }
    $slug = get_post_field('post_name', get_the_ID());
    if ('mechanical-engineering-learning-path' === $slug) {
        $d = av_rel_jobs_fetch('mechanical-engineering,process-manufacturing', 'av_tj_core_jobs');
        $head = 'Mechanical and process engineering jobs open now';
        $note = 'Live jobs from TechJobs360. Finish the path, then apply.';
    } elseif ('ai-for-engineers-learning-path' === $slug || 'ai-courses' === $slug) {
        $d = av_rel_jobs_fetch('worldwide-remote-jobs', 'av_tj_jobs2');
        $head = 'Remote AI and technical jobs open now';
        $note = 'Live jobs from TechJobs360 where your new skills count.';
    } else {
        return $content;
    }
    if (empty($d['jobs'])) { return $content; }
    $h = '<div id="av-rel-jobs" style="margin:40px 0 8px;padding:24px;border:1px solid #DAD6CC;border-radius:12px;background:#F7F6F2">'
       . '<p style="margin:0 0 4px;font:700 13px/1 sans-serif;letter-spacing:.12em;color:#15803d">JOBS FOR YOU</p>'
       . '<h3 style="margin:0 0 6px;font-size:22px;line-height:1.25">' . esc_html($head) . '</h3>'
       . '<p style="margin:0 0 14px;font-size:15px;color:#555">' . esc_html($note) . '</p><ul style="list-style:none;margin:0;padding:0">';
    foreach ($d['jobs'] as $j) {
        $h .= '<li style="border-top:1px solid #E5E2D8"><a href="' . esc_url($j['url']) . '" target="_blank" rel="noopener" style="display:block;padding:12px 0;text-decoration:none;color:inherit"><b style="display:block;font-size:17px;line-height:1.3">' . esc_html($j['t']) . '</b>'
           . ($j['co'] ? '<span style="font-size:14px;color:#555">' . esc_html($j['co']) . '</span> · ' : '') . '<span style="font-size:14px;color:#15803d;font-weight:600">View on TechJobs360 →</span></a></li>';
    }
    $h .= '</ul>' . ($d['link'] ? '<p style="margin:14px 0 0"><a href="' . esc_url($d['link']) . '" target="_blank" rel="noopener" style="font-weight:600">See all jobs →</a></p>' : '') . '</div>';
    return $content . $h;
}, 30);
