// Render every SVG in <dir>/svg to <dir>/png at 2x using headless Chromium (Playwright).
// Usage: node docs/srs/tools/render_png.mjs docs/srs/uml
import { createRequire } from 'module';
import { readdirSync, readFileSync, mkdirSync } from 'fs';
import { join, resolve } from 'path';

const require = createRequire(resolve('frontend/package.json'));
const { chromium } = require('@playwright/test');

const dir = process.argv[2];
const svgDir = join(dir, 'svg');
const pngDir = join(dir, 'png');
mkdirSync(pngDir, { recursive: true });

const browser = await chromium.launch();
const page = await browser.newPage({ deviceScaleFactor: 2 });
for (const f of readdirSync(svgDir).filter((n) => n.endsWith('.svg')).sort()) {
  const svg = readFileSync(join(svgDir, f), 'utf8');
  const w = Number(/width="(\d+)"/.exec(svg)[1]);
  const h = Number(/height="(\d+)"/.exec(svg)[1]);
  await page.setViewportSize({ width: w, height: h });
  await page.setContent(`<html><body style="margin:0">${svg}</body></html>`);
  await page.screenshot({ path: join(pngDir, f.replace('.svg', '.png')), clip: { x: 0, y: 0, width: w, height: h } });
}
await browser.close();
console.log('rendered PNGs to', pngDir);
