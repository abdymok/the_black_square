import { chromium } from "playwright";

const expected = { observations: 1281, deaths: 606, total: 1887 };
const viewports = [
  { width: 320, height: 896, mobile: true, touch: true },
  { width: 375, height: 896, mobile: true, touch: true },
  { width: 414, height: 896, mobile: true, touch: true },
  { width: 1280, height: 900, mobile: false, touch: false },
];
const failures = [];
const browser = await chromium.launch({ headless: true });

try {
  for (const viewport of viewports) {
    const page = await browser.newPage({
      viewport: { width: viewport.width, height: viewport.height },
      isMobile: viewport.mobile,
      hasTouch: viewport.touch,
    });
    page.on("pageerror", error => failures.push(`pageerror ${viewport.width}px: ${error.message}`));

    const response = await page.goto("http://127.0.0.1:4173/", { waitUntil: "networkidle" });
    if (!response?.ok()) failures.push(`page response ${viewport.width}px: ${response?.status()}`);

    await page.waitForFunction(() => document.querySelectorAll(".mark").length > 0);
    const counts = await page.evaluate(() => ({
      observations: document.querySelectorAll(".mark:not(.red)").length,
      deaths: document.querySelectorAll(".mark.red").length,
      total: document.querySelectorAll(".mark").length,
      scrollWidth: document.documentElement.scrollWidth,
      clientWidth: document.documentElement.clientWidth,
      scrollHeight: document.documentElement.scrollHeight,
      clientHeight: document.documentElement.clientHeight,
    }));
    for (const key of ["observations", "deaths", "total"]) {
      if (counts[key] !== expected[key]) {
        failures.push(`${key} at ${viewport.width}px: ${counts[key]}, expected ${expected[key]}`);
      }
    }
    if (counts.scrollWidth > counts.clientWidth || counts.scrollHeight > counts.clientHeight) {
      failures.push(`document overflow at ${viewport.width}px: ${JSON.stringify(counts)}`);
    }

    const black = page.locator(".mark:not(.red)").first();
    if (viewport.touch) {
      const box = await black.boundingBox();
      if (!box) failures.push(`missing black mark bounds at ${viewport.width}px`);
      else await page.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2);
    } else {
      await black.click();
    }
    if (!(await page.locator("#popup-layer").isVisible())) {
      failures.push(`black mark did not open detail at ${viewport.width}px`);
    }
    await page.keyboard.press("Escape");
    if (await page.locator("#popup-layer").isVisible()) {
      failures.push(`Escape did not close detail at ${viewport.width}px`);
    }

    const red = page.locator(".mark.red").first();
    await red.click();
    const heading = await page.locator("#popup-head").innerText();
    if (!heading.toLowerCase().includes("death (ledger unit)")) {
      failures.push(`red mark opened wrong detail at ${viewport.width}px: ${heading}`);
    }
    await page.locator("#close").click();
    if (await page.locator("#popup-layer").isVisible()) {
      failures.push(`close button did not close detail at ${viewport.width}px`);
    }

    await page.close();
  }
} finally {
  await browser.close();
}

if (failures.length) {
  console.error(failures.join("\n"));
  process.exit(1);
}
console.log("PASS: 1,281 observations and 606 death marks (1,887 total); popup, Escape, close button and overflow checks passed at 320, 375, 414 and 1280 px.");
