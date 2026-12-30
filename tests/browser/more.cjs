const { chromium } = require("../../.qa/node_modules/playwright-core"),
  assert = require("node:assert");
(async () => {
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  try {
    const page = await browser.newPage({
      viewport: { width: 810, height: 980 },
    });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e));
    page.setDefaultTimeout(7000);
    const c = (s) => page.locator(s).first().click();
    const act = (a) => c('[data-action="' + a + '"]');
    const amount = (t) =>
      page.waitForFunction(
        (t) => document.querySelector("#amount").innerText.includes(t),
        t,
      );
    const fill = (k, v) => page.fill("#" + k, v);
    await page.goto(process.env.WATT_TEST_URL);
    await page.waitForSelector("#method:not(:empty)");
    for (const a of ["model", "rates", "help"]) {
      await act(a);
      await page.waitForSelector("dialog[open]");
      await act("close");
    }
    await act("example");
    await amount("166.53");
    await page.selectOption("#meter", "postpaid");
    await act("tier");
    await page.fill('[data-key="end"]', "100");
    await page.fill('[data-key="price"]', "0.5");
    await act("tier");
    await page.locator('[data-key="price"]').last().fill("1");
    await amount("250.00");
    await page.check("#solar");
    await fill("used", "50");
    await amount("200.00");
    await page.check("#grid_input");
    await amount("250.00");
    await page.check("#readings");
    await fill("previous", "1500");
    await fill("current", "1800");
    await amount("250.00");
    await c('[data-mode="month"]');
    await fill("elapsed", "15");
    await fill("kwh", "150");
    await amount("250.00");
    await page.uncheck("#solar");
    await page.selectOption("#tariff", "reference");
    await amount("162.87");
    await page.getByRole("button", { name: "احسب الفاتورة" }).click();
    await page.waitForSelector("#save:enabled");
    await act("save");
    await page.waitForSelector('#toast:has-text("تم حفظ")');
    await page.waitForSelector("#save:enabled");
    await page.selectOption("#month", "7");
    await fill("kwh", "200");
    await amount("226.31");
    await act("save");
    await page.waitForSelector("#save:enabled");
    await act("history");
    await page.waitForSelector(".entry:nth-of-type(4)");
    for (const x of await page.locator(".entry input").all()) await x.check();
    await act("compare");
    await page.waitForSelector("#compare table");
    for (const ext of ["csv", "excel"]) {
      const download = page.waitForEvent("download");
      await c('a[href="/api/export/' + ext + '"]');
      console.log((await download).suggestedFilename());
    }
    await act("open");
    await page.waitForSelector('#notices .note:has-text("محفوظة")');
    await page.emulateMedia({ media: "print" });
    await page.pdf({ path: ".qa/report.pdf", format: "A4" });
    await page.emulateMedia({ media: "screen" });
    await act("history");
    page.on("dialog", (d) => d.accept());
    for (const n of [1, 0]) {
      await act("delete");
      await page.waitForFunction(
        (n) => document.querySelectorAll(".entry").length === n,
        n,
      );
    }
    await act("close");
    await act("reset");
    for (const width of [320, 375, 768, 900, 1024, 1360]) {
      await page.setViewportSize({ width, height: 850 });
      assert(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
        "width " + width,
      );
    }
    assert(!errors.length);
    console.log("Additional UI flows OK");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
