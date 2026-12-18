// Build report.pdf: pandoc Markdown -> standalone HTML -> Chromium PDF (A4, 25 mm margins, page numbers).
const { execFileSync } = require('node:child_process');
const { chromium } = require('playwright');
const path = require('node:path');

const here = __dirname;
const html = path.join(here, 'report.html');
execFileSync('pandoc', ['report.md', '--from', 'markdown', '--to', 'html5', '--standalone',
  '--template', 'template.html', '--embed-resources', '--resource-path', here, '-o', html], { cwd: here, stdio: 'inherit' });
(async () => {
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto('file://' + html, { waitUntil: 'load' });
await page.pdf({
  path: path.join(here, 'report.pdf'), format: 'A4', printBackground: true,
  margin: { top: '25mm', bottom: '25mm', left: '25mm', right: '25mm' },
  displayHeaderFooter: true, headerTemplate: '<span></span>',
  footerTemplate: '<div style="width:100%;text-align:center;font-family:\'Liberation Serif\',serif;font-size:9pt;color:#000;"><span class="pageNumber"></span></div>',
});
await browser.close();
console.log('wrote report.pdf');
})();
