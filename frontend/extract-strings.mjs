import { readFileSync } from 'node:fs';
const files = ['src/App.jsx', 'src/components/ChartsPanel.jsx', 'src/components/MoreInsights.jsx', 'src/components/ui/index.jsx'];
const dictionary = readFileSync('src/i18n.js', 'utf8');
const keys = new Set([...dictionary.matchAll(/^\s*'(.+?)'\s*:\s*\[/gm)].map(match => match[1]));
const values = new Set();
for (const file of files) {
  const source = readFileSync(file, 'utf8');
  for (const match of source.matchAll(/>([^<>]{3,})</g)) {
    const value = match[1].trim();
    if (value && !/[{}]/.test(value) && /[A-Za-z]{2}/.test(value)) values.add(value);
  }
}
console.log([...values].filter(value => !keys.has(value)).sort().join('\n'));
