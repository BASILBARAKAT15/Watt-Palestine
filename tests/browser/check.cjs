const { chromium } = require("../../.qa/node_modules/playwright-core"),
  assert = require("node:assert");
(async () => {
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  try {
    const page = await browser.newPage({
      viewport: { width: 1360, height: 1024 },
    });
    page.setDefaultTimeout(9000);
    const faults = [];
    page.on("pageerror", (e) => {
      console.error(e);
      faults.push(e);
    });
    page.on("response", (r) => {
      if (r.status() >= 400) console.log(r.url(), r.status());
    });
    await page.goto(process.env.WATT_TEST_URL);
    const click = (a) =>
      page
        .locator('[data-action="' + a + '"]')
        .first()
        .click();
    const wait = (t) => page.getByText(t, { exact: false }).first().waitFor();
    const check = async (name) => {
      await page.screenshot({ path: ".qa/" + name + ".png" });
      console.log(
        name,
        await page.locator("#amount").innerText(),
        await page.locator("#warnings").innerText(),
        await page.locator("#error").innerText(),
      );
      assert(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      );
    };
    await page.waitForSelector("#method:not(:empty)");
    await page.evaluate(() => document.fonts.ready);
    await check("start");
    await click("example");
    await wait("166.53");
    await check("desktop");
    await page.setViewportSize({ width: 375, height: 800 });
    await check("mobile");
    await page.locator(".hero").scrollIntoViewIfNeeded();
    await check("mobileResult");
    await click("reset");
    await page.fill("#gov", "Nablus");
    await page.locator("#gov + div button").first().click();
    await page.fill("#local", "نَابلس");
    await page.locator("#local + div button").first().click();
    await page.fill("#price", "٠٫٦");
    await page.fill("#kwh", "٣٠٠");
    await wait("180.00");
    await click("save");
    await wait("تم حفظ");
    await click("history");
    await page.locator(".entry").first().getByText("تعديل").click();
    await page.fill("#kwh", "400");
    await wait("240.00");
    await click("save");
    await page.waitForFunction(() =>
      document.getElementById("save").innerText.includes("حفظ"),
    );
    await click("history");
    page.once("dialog", (d) => d.accept());
    await page.locator(".entry").first().getByText("حذف").click();
    await page.locator(".entry").first().waitFor({ state: "detached" });
    await click("close");
    await click("devices");
    await page.selectOption("#catalog", "3");
    await click("add");
    await page.fill('[data-key="hours"]', "2");
    await wait("72.00");
    await check("devices");
    await page.locator('[data-mode="ml"]').click();
    await page.check("#demo");
    await page.locator("#save:enabled").waitFor({ timeout: 30000 });
    await check("demo");
    assert.equal(faults.length, 0);
    console.log("UI OK");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
