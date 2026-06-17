const fs = require('fs');
const path = require('path');

const file = process.argv[2];

if (!file) {
  console.error('Usage: node scripts/normalize-lcov.cjs <lcov.info>');
  process.exit(2);
}

const lcovPath = path.resolve(process.cwd(), file);

if (!fs.existsSync(lcovPath)) {
  console.error(`LCOV file not found: ${lcovPath}`);
  process.exit(1);
}

const original = fs.readFileSync(lcovPath, 'utf8');
const normalized = original
  .split(/\r?\n/)
  .map((line) => (line.startsWith('SF:') ? line.replace(/\\/g, '/') : line))
  .join('\n');

fs.writeFileSync(lcovPath, normalized.endsWith('\n') ? normalized : `${normalized}\n`);
console.log(`Normalized LCOV paths in ${lcovPath}`);
