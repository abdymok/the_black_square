import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { chromium } from "playwright";

const url = process.env.TEST_URL || "http://127.0.0.1:8000/index.html";
const cases = [
  { name: "320x568", width: 320, height: 568, touch: false },
  { name: "375x812", width: 375, height: 812, touch: false },
  { name: "414x896-touch", width: 414, height: 896, touch: true },
  { name: "1440x900", width: 1440, height: 900, touch: false },
];

await mkdir("artifacts", { recursive: true });
const browser = await chromium.launch({ headless: true });

try {
  for (const test of cases) {
    const context = await browser.newContext({
      viewport: { width: test.width, height: test.height },
      hasTouch: test.touch,
      isMobile: test.touch,
    });
    const page = await context.newPage();
    const pageErrors = [];
    page.on("pageerror", error => pageErrors.push(error.message));

    await page.goto(url, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(
      () => document.querySelectorAll("#field .mark").length === 1887,
      null,
      { timeout: 45000 }
    );

    const metrics = await page.evaluate(() => ({
      width: window.innerWidth,
      height: window.innerHeight,
      scrollWidth: document.documentElement.scrollWidth,
      scrollHeight: document.documentElement.scrollHeight,
      total: document.querySelectorAll("#field .mark").length,
      red: document.querySelectorAll("#field .mark.red").length,
      black: document.querySelectorAll("#field .mark:not(.red)").length,
      label: document.getElementById("field").getAttribute("aria-label"),
      firstMarkLabel: document.querySelector("#field .mark").getAttribute("aria-label"),
      observationColor: getComputedStyle(document.querySelector("#field .mark:not(.red)")).backgroundColor,
      deathColor: getComputedStyle(document.querySelector("#field .mark.red")).backgroundColor,
      first: document.querySelector("#field .mark").getBoundingClientRect().toJSON(),
      second: document.querySelectorAll("#field .mark")[1].getBoundingClientRect().toJSON(),
      last: document.querySelectorAll("#field .mark")[1886].getBoundingClientRect().toJSON(),
      field: document.getElementById("field").getBoundingClientRect().toJSON(),
      about: document.getElementById("about-control").getBoundingClientRect().toJSON(),
      guide: document.getElementById("guide-control").getBoundingClientRect().toJSON(),
      grid: (() => {
        const marks = Array.from(document.querySelectorAll("#field .mark"));
        const rects = marks.map(el => el.getBoundingClientRect());
        return {
          left: Math.min(...rects.map(r => r.left)),
          right: Math.max(...rects.map(r => r.right)),
          top: Math.min(...rects.map(r => r.top)),
          bottom: Math.max(...rects.map(r => r.bottom)),
        };
      })(),
      sequenceDates: Array.from(document.querySelectorAll("#field .mark")).map(el => el.dataset.date),
      sequenceKinds: Array.from(document.querySelectorAll("#field .mark")).map(el => el.dataset.kind),
    }));

    assert.equal(metrics.total, 1887, test.name + ": total mark count");
    assert.equal(metrics.red, 606, test.name + ": red death marks");
    assert.equal(metrics.black, 1281, test.name + ": black source marks");
    assert.equal(metrics.observationColor, "rgb(112, 112, 112)", test.name + ": observation luminance cue");
    assert.equal(metrics.deathColor, "rgb(128, 24, 39)", test.name + ": single restrained crimson");
    assert.equal(metrics.scrollWidth <= metrics.width, true, test.name + ": horizontal overflow");
    assert.equal(metrics.scrollHeight <= metrics.height, true, test.name + ": vertical overflow");
    assert.equal(metrics.label, "The Black Square, 1,887 marks", test.name + ": accessible label");
    assert.equal(await page.locator("#orientation").isVisible(), false, test.name + ": no fixed header");
    assert.equal(await page.locator("#surface-footer").isVisible(), false, test.name + ": no fixed footer");
    assert.match(await page.locator("#guide-control").innerText(), /Tap to inspect.*GA4 analytics/i, test.name + ": compact guide tile");
    await page.locator("#about-control").click();
    await page.waitForFunction(() => !document.getElementById("popup-layer").hidden);
    assert.match(await page.locator("#popup-body").innerText(), /source observations and a working ledger of deaths/i, test.name + ": About tile opens explanation");
    await page.keyboard.press("Escape");
    await page.waitForFunction(() => document.getElementById("popup-layer").hidden);
    await page.locator("#guide-control").click();
    await page.waitForFunction(() => !document.getElementById("popup-layer").hidden);
    assert.match(await page.locator("#popup-body").innerText(), /Tap a square to inspect its record/i, test.name + ": guide instruction");
    assert.match(await page.locator("#popup-body").innerText(), /Google Analytics \\(GA4\\)/i, test.name + ": analytics disclosure");
    await page.keyboard.press("Escape");
    await page.waitForFunction(() => document.getElementById("popup-layer").hidden);
    assert.equal(metrics.sequenceDates.length, 1887, test.name + ": every mark has a date");
    assert.equal(metrics.sequenceDates.every((date, i, dates) => i === 0 || dates[i - 1] <= date), true, test.name + ": one nondecreasing date sequence");
    assert.equal(metrics.sequenceKinds.includes("observation") && metrics.sequenceKinds.includes("unit"), true, test.name + ": both record types share the sequence");
    assert.match(metrics.firstMarkLabel, /^Mark 0001, \d+ [A-Z][a-z]{2} 2026, source observation, /, test.name + ": accessible label includes sequence, date and type");
    assert.ok(metrics.about.width > metrics.first.width * 2.4 && metrics.about.width < metrics.first.width * 2.6, test.name + ": About control is 2.5 marks wide");
    assert.ok(metrics.guide.width > metrics.first.width * 2.4 && metrics.guide.width < metrics.first.width * 2.6, test.name + ": guide control is 2.5 marks wide");
    assert.ok(Math.abs(metrics.first.bottom - metrics.grid.bottom) < 1, test.name + ": first mark touches the grid's bottom edge");
    assert.equal(Math.abs(metrics.first.top - metrics.second.top) < 1, true, test.name + ": sequence initially moves left");
    assert.equal(metrics.last.top < metrics.first.top, true, test.name + ": sequence rises toward the top");
    assert.ok(Math.abs(metrics.last.left - metrics.grid.left) < 1, test.name + ": final mark touches the grid's left edge");
    assert.ok(Math.abs(metrics.last.top - metrics.grid.top) < 1, test.name + ": final mark touches the grid's top edge");

    await page.screenshot({ path: "artifacts/black-square-" + test.name + ".png" });

    const firstObservation = page.locator("#field .mark:not(.red)").first();
    if (!test.touch) {
      await firstObservation.hover();
      assert.match(await page.locator("#readout").innerText(), /Mark 0001.*1 Oct 2026.*source observation/i, test.name + ": hover readout follows the focused record");
    }
    if (test.touch) {
      await firstObservation.tap();
      assert.equal(await page.locator("#popup-layer").isHidden(), true, test.name + ": first tap selects without opening");
      assert.match(await page.locator("#readout").innerText(), /selected — tap again to open/i, test.name + ": touch selection gives a clear next action");
      await firstObservation.tap();
    } else await firstObservation.click();
    await page.waitForFunction(() => !document.getElementById("popup-layer").hidden);
    assert.match(await page.locator("#popup-head").innerText(), /^0001 .*SOURCE OBSERVATION/i);
    assert.equal(
      await page.locator("#project-note a").getAttribute("href"),
      "https://abdymok.github.io/the-ladder/"
    );
    await page.keyboard.press("Escape");
    await page.waitForFunction(() => document.getElementById("popup-layer").hidden);

    await firstObservation.focus();
    const beforeFocus = await firstObservation.evaluate(el =>
      Array.prototype.indexOf.call(el.parentElement.children, el)
    );
    await page.keyboard.press("ArrowLeft");
    const afterFocus = await page.evaluate(() =>
      Array.prototype.indexOf.call(
        document.getElementById("field").children,
        document.activeElement
      )
    );
    assert.equal(afterFocus, beforeFocus + 1, test.name + ": left arrow follows the right-to-left sequence");
    const verticalStart = Math.min(100, Math.max(0, Math.floor(metrics.total / 2)));
    const verticalExpected = await page.evaluate(startIndex => {
      const marks = Array.from(document.querySelectorAll("#field .mark"));
      const current = marks[startIndex].getBoundingClientRect();
      const rows = marks.map(el => el.getBoundingClientRect());
      const above = rows.filter(r => r.top < current.top - 1);
      const nearestTop = Math.max(...above.map(r => r.top));
      return marks.reduce((best, el, i) => {
        const r = el.getBoundingClientRect();
        if (Math.abs(r.top - nearestTop) > 1) return best;
        const distance = Math.abs((r.left + r.right) / 2 - (current.left + current.right) / 2);
        return !best || distance < best.distance ? { index: i, distance } : best;
      }, null).index;
    }, verticalStart);
    await page.locator("#field .mark").nth(verticalStart).focus();
    await page.keyboard.press("ArrowUp");
    const verticalActual = await page.evaluate(() =>
      Array.prototype.indexOf.call(document.querySelectorAll("#field .mark"), document.activeElement)
    );
    assert.equal(verticalActual, verticalExpected, test.name + ": ArrowUp selects the nearest mark in the adjacent visual row");
    await page.keyboard.press("Enter");
    await page.waitForFunction(() => !document.getElementById("popup-layer").hidden);
    assert.ok((await page.locator("#popup-head").innerText()).length > 0, "Enter opens the focused mark");
    await page.keyboard.press("Escape");
    await page.waitForFunction(() => document.getElementById("popup-layer").hidden);

    const firstDeath = page.locator("#field .mark.red").first();
    if (test.touch) { await firstDeath.tap(); await firstDeath.tap(); }
    else await firstDeath.click();
    await page.waitForFunction(
      () => document.getElementById("popup-note").textContent.includes("556")
    );
    const deathNote = await page.locator("#popup-note").innerText();
    assert.match(deathNote, /606 deaths/);
    assert.match(deathNote, /556 through 2026-12-12/);
    assert.equal(await page.locator("#popup").evaluate(el => getComputedStyle(el).backgroundColor), "rgb(11, 11, 11)", "death popup uses the same ink background");
    assert.doesNotMatch(await page.locator("#popup-body").innerText(), /not reassessed since v1\.0\.3/i, "internal version language is not public");
    assert.ok((await page.locator("#popup-body .lead").count()) > 0, "death account uses the lead hierarchy");
    assert.ok((await page.locator("#popup-body a[href]").count()) > 0, "death record source links");
    await page.locator("#close").click();
    await page.waitForFunction(() => document.getElementById("popup-layer").hidden);

    assert.deepEqual(pageErrors, [], test.name + ": JavaScript errors");
    console.log(test.name + ": PASS " + JSON.stringify(metrics));
    await context.close();
  }
} finally {
  await browser.close();
}
