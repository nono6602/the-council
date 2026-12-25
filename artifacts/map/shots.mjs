import { chromium } from 'playwright';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
const project = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const browser = await chromium.launch({headless:true});
const page = await browser.newPage({viewport:{width:1440,height:1000}, acceptDownloads:true});
const errors=[]; page.on('console',m=>{if(m.type()==='error')errors.push(m.text())}); page.on('pageerror',e=>errors.push(e.message));
await page.goto(pathToFileURL(path.join(project, 'runtime-logic-map.html')).href);
const tabs=await page.locator('.tab').evaluateAll(bs=>bs.map(b=>b.dataset.tab));
for (const [i,t] of tabs.entries()) {
  await page.locator(`[data-tab="${t}"]`).click();
  await page.waitForTimeout(220);
  const info=await page.evaluate(()=>({title:document.querySelector('#diagramTitle').textContent,nodes:document.querySelectorAll('.ct-node').length,edges:document.querySelectorAll('.ct-edge').length,scrollW:document.documentElement.scrollWidth,clientW:document.documentElement.clientWidth}));
  console.log(t, info);
  await page.screenshot({path:path.join(project, `artifacts/map/desktop-${String(i+1).padStart(2,'0')}-${t}.png`)});
}
console.log('errors',errors);
await browser.close();
