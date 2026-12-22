import assert from "node:assert/strict";
import { chromium } from "playwright";

const base=process.env.TEST_URL||"http://127.0.0.1:8000/v2-preview.html";
const browser=await chromium.launch({headless:true});
const failures=[];
try{
 for(const width of [320,375,414,1440]){
  const page=await browser.newPage({viewport:{width,height:900},isMobile:width<500,hasTouch:width<500});
  page.on("pageerror",error=>failures.push(width+"px page error: "+error.message));
  const response=await page.goto(base,{waitUntil:"networkidle"});
  assert.equal(response?.ok(),true,width+"px page response");
  await page.waitForFunction(()=>document.documentElement.dataset.feedStatus==="loaded");
  assert.equal(await page.locator("#measure-d").innerText(),"666",width+"px D");
  assert.equal(await page.locator("#measure-a").innerText(),"Not computed",width+"px A");
  assert.equal(await page.locator("#measure-p").innerText(),"≥616",width+"px P");
  assert.equal(await page.locator("#mark-total").innerText(),"2,054",width+"px total marks");
  assert.equal(await page.locator("#field .observation").count(),1388,width+"px observation marks");
  assert.equal(await page.locator("#field .death").count(),666,width+"px death marks");
  assert.match(await page.locator("#lineage-note").innerText(),/count only.*not chronological/i);
  const dims=await page.evaluate(()=>({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
  assert.ok(dims.scroll<=dims.width,width+"px horizontal overflow");
  const death=page.locator("#field .death").first();
  if(width<500)await death.tap();else await death.click();
  assert.equal(await page.locator("#detail").evaluate(el=>el.open),true,width+"px detail dialog");
  assert.ok(await page.locator("#detail-sources li").count()>0,width+"px source metadata");
  await page.locator("#close-detail").click();
  assert.equal(await page.locator("#detail").evaluate(el=>el.open),false,width+"px dialog close");
  await page.close();
 }
 assert.deepEqual(failures,[]);
}finally{await browser.close();}
console.log("Black Square v2 preview browser checks PASS: 320, 375, 414 and 1440px.");
