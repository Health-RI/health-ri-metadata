// Run from the isolated npm installation with an explicit destination path.
const fs = require('node:fs');
const chromium = require('@sparticuz/chromium');
(async () => {
  const output = process.argv[2];
  if (!output) throw new Error('Provide an output path for the Puppeteer configuration.');
  const executablePath = await chromium.executablePath();
  fs.writeFileSync(output, JSON.stringify({
    executablePath, args: chromium.args, headless: true,
  }, null, 2) + '\n');
})().catch(err => { console.error(err); process.exitCode = 1; });
