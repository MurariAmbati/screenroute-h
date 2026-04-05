// made by murari ambati
const fs = require('fs');
const files = [
  'frontend/src/app/agent/page.tsx',
  'frontend/src/app/api/agent/route.ts'
];
files.forEach(f => {
  let lines = fs.readFileSync(f, 'utf8').split('\n');
  let out = [];
  for (let line of lines) {
    let t = line.trim();
    if (/^\/\*.*\*\/$/.test(t)) continue;
    if (/^\/\//.test(t) && !/^\/\/\s*@/.test(t)) continue;
    if (/^\{\/\*.*\*\/\}$/.test(t)) continue;
    out.push(line);
  }
  // Remove consecutive blank lines (max 1)
  let final = [];
  let lastBlank = false;
  for (let line of out) {
    if (line.trim() === '') {
      if (!lastBlank) final.push(line);
      lastBlank = true;
    } else {
      final.push(line);
      lastBlank = false;
    }
  }
  fs.writeFileSync(f, final.join('\n'));
  console.log(f + ': ' + lines.length + ' -> ' + final.length + ' lines');
});
