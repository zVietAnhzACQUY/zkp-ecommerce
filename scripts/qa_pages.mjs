import {chromium} from '@playwright/test';
import {mkdir} from 'node:fs/promises';
await mkdir('test-results/visual',{recursive:true});const browser=await chromium.launch();
for(const [path,name] of [['/eshop','eshop-home'],['/partner','partner-home'],['/eshop/catalog','catalog'],['/eshop/p/e-lamp','detail'],['/research','research']]){
 const page=await browser.newPage({viewport:{width:1440,height:1000}});await page.goto('http://localhost:5179'+path);await page.waitForLoadState('networkidle');
 await page.screenshot({path:`test-results/visual/${name}.png`,fullPage:true});await page.setViewportSize({width:390,height:844});await page.screenshot({path:`test-results/visual/${name}-mobile.png`,fullPage:true});
 const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth);if(overflow)throw Error('Mobile horizontal overflow: '+path);await page.close();
}
await browser.close();console.log('Five public product pages captured desktop/mobile; no horizontal overflow.');
