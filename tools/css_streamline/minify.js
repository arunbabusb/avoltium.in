// stdin CSS -> stdout minified CSS (csso, no restructuring across rules)
const csso = require('csso'); let s = '';
process.stdin.on('data', d => s += d).on('end', () => process.stdout.write(csso.minify(s, {restructure: false, comments: false}).css));
