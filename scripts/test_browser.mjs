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
      () => document.querySelectorAll("#field .mark").length === 2291,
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
      grey: document.querySelectorAll("#field .mark:not(.red)").length,
      label: document.getElementById("field").getAttribute("aria-label"),
      firstMarkLabel: document.querySelector("#field .mark").getAttribute("aria-label"),
      first: document.querySelector("#field .mark").getBoundingClientRect().toJSON(),
      second: document.querySelectorAll("#field .mark")[1].getBoundingClientRect().toJSON(),
      last: document.querySelectorAll("#field .mark")[2290].getBoundingClientRect().toJSON(),
      field: document.getElementById("field").getBoundingClientRect().toJSON(),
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

    assert.equal(metrics.total, 2291, test.name + ": total mark count");
    assert.equal(metrics.red, 754, test.name + ": red fatality symbols");
    assert.equal(metrics.grey, 1537, test.name + ": grey source marks");
    assert.equal(metrics.scrollWidth <= metrics.width, true, test.name + ": horizontal overflow");
    assert.equal(metrics.scrollHeight <= metrics.height, true, test.name + ": vertical overflow");
    assert.equal(metrics.label, "The Black Square, 2,291 marks", test.name + ": accessible label");
    assert.equal(metrics.sequenceDates.length, 2291, test.name + ": every mark has a date");
    const khmelnytskyDate = await page.locator('#field .mark[data-record-id="obs-ua-khm-khmelnytsky-district-2026-12-05-residential-strike-01"]').getAttribute("data-date");
    assert.equal(khmelnytskyDate, "2026-12-05", test.name + ": embedded date in Khmelnytsky record");
    assert.equal(metrics.sequenceDates.every((date, i, dates) => i === 0 || dates[i - 1] <= date), true, test.name + ": one nondecreasing date sequence");
    assert.equal(metrics.sequenceKinds.includes("observation") && metrics.sequenceKinds.includes("unit"), true, test.name + ": both record types share the sequence");
    assert.match(metrics.firstMarkLabel, /^Mark 1, /, test.name + ": first mark exposes sequence number");
    assert.equal(await page.locator("#field .mark").first().getAttribute("data-date"), "2026-10-01", test.name + ": chronology begins on 1 October");
    assert.equal(await page.locator("#field .mark").first().getAttribute("aria-label"), metrics.firstMarkLabel, test.name + ": first mark has its chronological accessible name");
    const firstFourDays = await page.locator("#field .mark").evaluateAll(marks => marks.filter(mark => mark.dataset.date >= "2026-10-01" && mark.dataset.date <= "2026-10-04").map(mark => ({ date: mark.dataset.date, kind: mark.dataset.kind })));
    assert.ok(firstFourDays.some(mark => mark.date === "2026-10-01" && mark.kind === "observation"), test.name + ": 1 October has source observations");
    assert.equal(firstFourDays.filter(mark => mark.kind === "unit").length, 10, test.name + ": 1–4 October contain the ten newly reconciled individual death marks");
    assert.equal(await page.locator("#field .mark.red").first().getAttribute("data-date"), "2026-10-01", test.name + ": first death mark is dated 1 October");
    assert.equal(await page.locator("#field .mark").first().evaluate(el => el.tagName), "BUTTON", test.name + ": marks are native buttons");
    assert.equal(await page.locator("#field .mark").evaluateAll(marks => marks.every(mark => (mark.getAttribute("aria-label") || "").trim().length > 0)), true, test.name + ": every mark has an accessible name");
    assert.equal(await page.locator("#popup").getAttribute("aria-modal"), "true", test.name + ": record popup is modal");
    assert.equal(await page.locator("#about").getAttribute("aria-modal"), "true", test.name + ": About panel is modal");
    assert.ok(Math.abs(metrics.first.right - metrics.grid.right) < 1, test.name + ": first mark touches the grid's right edge");
    assert.ok(Math.abs(metrics.first.bottom - metrics.grid.bottom) < 1, test.name + ": first mark touches the grid's bottom edge");
    assert.equal(Math.abs(metrics.first.top - metrics.second.top) < 1, true, test.name + ": sequence initially moves left");
    assert.equal(metrics.last.top < metrics.first.top, true, test.name + ": sequence rises toward the top");
    assert.ok(Math.abs(metrics.last.left - metrics.grid.left) < 1, test.name + ": final mark touches the grid's left edge");
    assert.ok(Math.abs(metrics.last.top - metrics.grid.top) < 1, test.name + ": final mark touches the grid's top edge");

    await page.screenshot({ path: "artifacts/black-square-" + test.name + ".png" });

    const firstObservation = page.locator("#field .mark:not(.red)").first();
    if (test.touch) await firstObservation.tap();
    else await firstObservation.click();
    await page.waitForFunction(() => !document.getElementById("popup-layer").hidden);
    assert.match(await page.locator("#popup-head").innerText(), /^0001\s+Source observation$/i, test.name + ": popup number matches chronological position");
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
    await page.keyboard.press("Enter");
    await page.waitForFunction(() => !document.getElementById("popup-layer").hidden);
    assert.ok((await page.locator("#popup-head").innerText()).length > 0, "Enter opens the focused mark");
    await page.keyboard.press("Escape");
    await page.waitForFunction(() => document.getElementById("popup-layer").hidden);

    const firstDeath = page.locator("#field .mark.red").first();
    if (test.touch) await firstDeath.tap();
    else await firstDeath.click();
    await page.waitForFunction(
      () => document.getElementById("popup-note").textContent.includes("703")
    );
    const deathNote = await page.locator("#popup-note").innerText();
    assert.match(deathNote, /760/);
    assert.match(deathNote, /753 individual marks/);
    assert.match(deathNote, /703 through 2026-12-30/);
    const deathBody = await page.locator("#popup-body").innerText();
    assert.match(deathBody, /Public-minimum status: not supplied/, test.name + ": absent per-record public-minimum status is not invented");
    assert.ok((await page.locator("#popup-body a[href]").count()) > 0, "death record source links");
    await page.locator("#close").click();
    await page.waitForFunction(() => document.getElementById("popup-layer").hidden);

    const zapAggregate = page.locator('#field .mark[data-record-id="UA-ZAP-ZAPORIZHIA-2026-12-22-EVENING-ATTACK-SIX-KILLED::aggregate"]');
    assert.equal(await zapAggregate.count(), 1, test.name + ": six-death aggregate is one symbol");
    if (test.touch) await zapAggregate.tap(); else await zapAggregate.click();
    await page.waitForFunction(() => !document.getElementById("popup-layer").hidden);
    assert.match(await page.locator("#popup-body").innerText(), /One aggregate symbol representing 6 documented deaths/);
    assert.match(await page.locator("#popup-body").innerText(), /individual victims are not split into marks/);
    await page.locator("#close").click();
    await page.waitForFunction(() => document.getElementById("popup-layer").hidden);

    const kramatorskDeath = page.locator('#field .mark[data-record-id="UA-DON-KRAMATORSK-2026-10-08-TWO-BUSES-STRIKE::unit:1"]');
    if (test.touch) await kramatorskDeath.tap();
    else await kramatorskDeath.click();
    await page.waitForFunction(() => !document.getElementById("popup-layer").hidden);
    assert.doesNotMatch(await page.locator("#popup-body").innerText(), /selected-subtotal row/i, test.name + ": internal subtotal wording is not shown");
    await page.locator("#close").click();
    await page.waitForFunction(() => document.getElementById("popup-layer").hidden);

    // Caption strip and About panel
    const strip = await page.locator("#cap").boundingBox();
    assert.ok(metrics.grid.bottom <= strip.y + 0.5, test.name + ": caption strip sits below the squares");
    assert.equal(await page.locator("#cap").evaluate(el => el.scrollWidth <= el.clientWidth), true, test.name + ": caption fits on one line");
    await page.locator("#about-open").click();
    assert.equal(await page.locator("#about-layer").isVisible(), true, test.name + ": About opens");
    assert.equal(await page.locator("#about-dates").evaluate(el => el.nextElementSibling.id), "about-links", test.name + ": links immediately follow the dates");
    assert.match(await page.locator("#about").innerText(), /Military deaths are not counted/);
    assert.match(await page.locator("#about").innerText(), /92-day record closes/);
    assert.match(await page.locator("#about").innerText(), /753 individual marks and one separate aggregate symbol/);
    assert.doesNotMatch(await page.locator("#about").innerText(), /690 individual marks/);
    assert.match(await page.locator("#cap").innerText(), /deaths to 30 Dec/);
    assert.match(await page.locator("#about").innerText(), /first death entered in the ledger is dated 1 October 2026/i, test.name + ": opening death date is explained");
    assert.match(await page.locator("#about").innerText(), /opening days include individual deaths/i, test.name + ": opening date gap is explained");
    assert.deepEqual(await page.locator("#about-links a").evaluateAll(links => links.map(a => a.href)), [
      "https://abdymok.github.io/the-ladder/",
      "https://abdymok.github.io/40/articles/critical-infrastructure-damage.html",
      "https://abdymok.github.io/",
    ]);
    assert.match(await page.locator("#about-figures").innerText(), /1,537 source observations.*760 deaths.*753 individual marks.*NOT_COMPUTED.*703/);
    await page.screenshot({ path: "artifacts/black-square-" + test.name + "-about.png" });
    await page.keyboard.press("Escape");
    assert.equal(await page.locator("#about-layer").isHidden(), true, test.name + ": Escape closes About");
    assert.equal(await page.evaluate(() => document.activeElement.id), "about-open", test.name + ": focus returns to About");
    assert.deepEqual(pageErrors, [], test.name + ": JavaScript errors");
    console.log(test.name + ": PASS " + JSON.stringify(metrics));
    await context.close();
  }
} finally {
  await browser.close();
}
