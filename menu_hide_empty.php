/**
 * Avoltium menu: hide links to categories that have no posts yet (switch off to show them all).
 *
 * The News menu lists categories the news robot fills over time. Until one has a
 * post its page is empty, so the link is left out; it comes back by itself as
 * soon as the category (or one of its sub-categories) gets a post.
 */
add_filter('wp_nav_menu_objects', function ($items) {
    $drop = [];
    foreach ($items as $it) {
        if ($it->type !== 'taxonomy' || $it->object !== 'category') { continue; }
        $term = get_term((int) $it->object_id, 'category');
        if (!$term || is_wp_error($term)) { continue; }
        $total = (int) $term->count;
        if (!$total) {
            foreach ((array) get_term_children((int) $it->object_id, 'category') as $cid) {
                $child = get_term((int) $cid, 'category');
                if ($child && !is_wp_error($child)) { $total += (int) $child->count; }
            }
        }
        if (!$total) { $drop[(int) $it->ID] = true; }
    }
    if (!$drop) { return $items; }
    return array_values(array_filter($items, function ($it) use ($drop) {
        return empty($drop[(int) $it->ID]) && empty($drop[(int) $it->menu_item_parent]);
    }));
}, 20);
