// stdin [{css, ranges, url}, ...] = the same stylesheet as served in different ways (LiteSpeed-minified or original).
// Rules used in any version are matched by (wrapping at-rules + selector), whitespace-free, and kept from the
// main version (the LiteSpeed one most pages get), in its order. @font-face/@keyframes kept; @import dropped;
// relative url() made absolute; minified without restructuring.
const postcss = require('postcss'); const csso = require('csso'); let s = '';
const norm = x => x.replace(/\s+/g, '').toLowerCase();
const keyOf = rule => { let k = norm(rule.selector); let p = rule.parent; while (p && p.type === 'atrule') { k = '@' + p.name + norm(p.params) + '{' + k; p = p.parent; } return k; };
const inKeyframes = rule => rule.parent && rule.parent.type === 'atrule' && /keyframes/i.test(rule.parent.name);
process.stdin.on('data', d => s += d).on('end', () => {
  const vs = JSON.parse(s);
  const used = new Set(); let usedCount = 0;
  for (const v of vs) {
    const starts = new Set(v.ranges.map(r => r[0]));
    postcss.parse(v.css).walkRules(rule => { if (!inKeyframes(rule) && starts.has(rule.source.start.offset)) { used.add(keyOf(rule)); usedCount++; } });
  }
  const main = vs.find(v => /\/litespeed\//.test(v.url)) || vs[0];
  const root = postcss.parse(main.css); let kept = 0; const found = new Set();
  root.walkAtRules('import', a => a.remove());
  root.walkRules(rule => {
    if (inKeyframes(rule)) return;
    const k = keyOf(rule);
    if (used.has(k)) { kept++; found.add(k); } else rule.remove();
  });
  let again = true;
  while (again) { again = false; root.walkAtRules(at => { if (/^(media|supports|layer|container|document)$/i.test(at.name) && (!at.nodes || at.nodes.length === 0)) { at.remove(); again = true; } }); }
  const abs = (m, q, u) => 'url(' + q + new URL(u, main.url).href + q + ')';
  let out = root.toString().replace(/url\(\s*(['"]?)(?!data:|https?:|\/\/|#)([^'")]+)\1\s*\)/gi, abs);
  process.stderr.write(`used ${used.size} distinct rules (${usedCount} hits) in ${vs.length} versions; kept ${kept} rules from ${main.url.slice(-50)}; not found in main version ${[...used].filter(k => !found.has(k)).length}`);
  if ([...used].some(k => !found.has(k))) process.stderr.write('\nmissing e.g. ' + [...used].filter(k => !found.has(k)).slice(0, 3).join(' || ').slice(0, 300));
  process.stdout.write(csso.minify(out, {restructure: false}).css);
});
