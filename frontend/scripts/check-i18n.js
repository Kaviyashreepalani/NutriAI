// Checks the bundled translations in src/locales:
//  1. every language has exactly the English keys,
//  2. every language keeps the same {{placeholders}},
//  3. every static t('key') used in src/ exists in English.
// Run: npm run i18n:check
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const localesDir = path.join(root, 'src', 'locales');
const languages = ['en', 'ta', 'hi', 'te', 'ml'];
const PLURAL = /_(zero|one|two|few|many|other)$/;

const flatten = (obj, prefix = '', out = {}) => {
  for (const [k, v] of Object.entries(obj)) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v)) flatten(v, key, out);
    else out[key] = String(v);
  }
  return out;
};

const load = (lang) => {
  const file = path.join(localesDir, `${lang}.json`);
  if (!fs.existsSync(file)) {
    console.error(`Missing ${file}. Run: python3 scripts/i18n/build.py`);
    process.exit(1);
  }
  return flatten(JSON.parse(fs.readFileSync(file, 'utf-8')));
};

const placeholders = (s) => [...s.matchAll(/{{\s*(\w+)\s*}}/g)].map((m) => m[1]).sort().join(',');

let errors = 0;
const report = (msg, keys) => {
  if (!keys.length) return;
  errors += keys.length;
  console.error(`${msg} (${keys.length}):`);
  keys.slice(0, 15).forEach((k) => console.error(`  - ${k}`));
  if (keys.length > 15) console.error(`  ... and ${keys.length - 15} more`);
};

const en = load('en');
for (const lang of languages.slice(1)) {
  const t = load(lang);
  report(`${lang}: missing keys`, Object.keys(en).filter((k) => !(k in t)));
  report(`${lang}: extra keys`, Object.keys(t).filter((k) => !(k in en)));
  report(
    `${lang}: placeholder mismatch`,
    Object.keys(en).filter((k) => k in t && placeholders(en[k]) !== placeholders(t[k])),
  );
}

// Static keys used in code: t('a.b'), i18nKey="a.b", tx(t, 'a.b')
const files = [];
const walk = (dir) => {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(p);
    else if (/\.(ts|tsx)$/.test(entry.name) && !/\.test\./.test(entry.name)) files.push(p);
  }
};
walk(path.join(root, 'src'));

const known = new Set([...Object.keys(en), ...Object.keys(en).map((k) => k.replace(PLURAL, ''))]);
const used = new Set();
const patterns = [/\bt\(\s*['"]([a-z][\w.]*\.[\w.]+)['"]/g, /i18nKey=["']([a-z][\w.]*\.[\w.]+)["']/g, /\btx\(\s*t\s*,\s*['"]([a-z][\w.]*\.[\w.]+)['"]/g];
for (const file of files) {
  const src = fs.readFileSync(file, 'utf-8');
  for (const re of patterns) for (const m of src.matchAll(re)) used.add(m[1]);
}
report('Keys used in code but missing from en.json', [...used].filter((k) => !known.has(k)).sort());

if (errors) {
  console.error(`\ni18n check failed with ${errors} problem(s).`);
  process.exit(1);
}
console.log(`i18n OK: ${languages.length} languages, ${Object.keys(en).length} keys each, ${used.size} static keys used in code.`);
