// Renderiza frames de la escena HTML con Playwright y los escribe como JPEG concatenados a stdout.
// Uso: node render.cjs <pagina.html> <tiempos.json>
const { chromium } = require("playwright");
const fs = require("fs");
const { pathToFileURL } = require("url");

(async () => {
  const [page_path, times_path] = process.argv.slice(2);
  const times = JSON.parse(fs.readFileSync(times_path, "utf-8"));
  const browser = await chromium.launch({ args: ["--allow-file-access-from-files"] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await page.goto(pathToFileURL(page_path).href);
  await page.evaluate(() => window.__ready);
  await page.evaluate(() => document.fonts.ready);
  for (let i = 0; i < times.length; i++) {
    await page.evaluate(t => setT(t), times[i]);
    const jpg = await page.screenshot({ type: "jpeg", quality: 93 });
    if (!process.stdout.write(jpg)) await new Promise(r => process.stdout.once("drain", r));
    if (i % 90 === 0) process.stderr.write(`  frame ${i}/${times.length}\n`);
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
