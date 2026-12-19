// Exercise the visitor path against either a local static server or GitHub Pages.
const { chromium } = require("@playwright/test");
const assert = require("node:assert/strict");
async function check() {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage();
    const unexpected = [];
    page.on("request", (r) => {
      if (r.url().includes("/api/") || r.headers().authorization)
        unexpected.push(r.url());
    });
    page.on("pageerror", (e) => unexpected.push(e.message));
    await page.goto(process.argv[2], {
      waitUntil: "domcontentloaded",
      timeout: 45000,
    });
    await page.locator("#papers article").first().waitFor();
    assert.match(await page.locator("#stats").innerText(), /1,200/);
    await page.locator("#query").fill("traffic forecasting");
    await page.locator("#papers article").first().waitFor();
    assert.match(
      await page.locator("#papers article a").first().textContent(),
      /traffic/i,
    );
    await page.getByText("Reset", { exact: true }).click();
    await page.locator("#concepts button").first().click();
    await page.locator("#ideas").click();
    assert.equal(await page.locator("#questions article").count(), 35);
    await page.locator("#questions summary").first().click();
    assert.ok(
      await page.locator("#questions details[open] a").first().isVisible(),
    );
    await page.emulateMedia({ colorScheme: "light" });
    await page.locator("#theme").click();
    const theme = await page.locator("html").getAttribute("data-theme");
    await page.getByLabel("Eureka home").click();
    await page.locator("#papers article").first().waitFor();
    assert.equal(await page.locator("html").getAttribute("data-theme"), theme);
    assert.equal(await page.locator("#query").inputValue(), "");
    assert.deepEqual(unexpected, []);
    console.log("Public atlas passed. No credentials or private API calls.");
  } finally {
    await browser.close();
  }
}
check().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
