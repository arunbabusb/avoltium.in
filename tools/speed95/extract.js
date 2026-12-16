// stdin {css, ranges, url} -> stdout: the used rules only, in their @media/@supports wrappers, same order;
// every @font-face and @keyframes kept; @import dropped; relative url() made absolute; minified (no restructure).
const postcss = require('postcss'); const csso = require('csso'); let s = '';
process.stdin.on('data', d => s += d).on('end', () => {
  const {css, ranges, url} = JSON.parse(s);
  const starts = new Set(ranges.map(r => r[0]));
  const root = postcss.parse(css); let kept = 0;
  root.walkAtRules('import', a => a.remove());
  root.walkRules(rule => {
    if (rule.parent && rule.parent.type === 'atrule' && /keyframes/i.test(rule.parent.name)) return;
    const off = rule.source && rule.source.start ? rule.source.start.offset : -1;
    if (!starts.has(off)) rule.remove(); else kept++;
  });
  process.stderr.write('kept ' + kept + ' of ' + ranges.length + ' used rules\n');
  let again = true;
  while (again) { again = false; root.walkAtRules(at => { if (/^(media|supports|layer|container|document)$/i.test(at.name) && (!at.nodes || at.nodes.length === 0)) { at.remove(); again = true; } }); }
  let out = root.toString().replace(/url\(\s*(['"]?)(?!data:|https?:|\/\/|#|\/)([^'")]+)\1\s*\)/gi, (m, q, u) => 'url(' + q + new URL(u, url).href + q + ')');
  out = out.replace(/url\(\s*(['"]?)(\/(?!\/)[^'")]+)\1\s*\)/gi, (m, q, u) => 'url(' + q + new URL(u, url).href + q + ')');
  process.stdout.write(csso.minify(out, {restructure: false}).css);
});
