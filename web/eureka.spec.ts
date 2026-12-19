import { test, expect } from "@playwright/test";
test("explore, retrieve, approve and export", async ({ page }) => {
  await page.goto("http://127.0.0.1:3000");
  await page.getByLabel("Workspace key").fill(process.env.EDITOR_KEY!);
  await page.getByText("Open workspace", { exact: false }).click();
  await expect(page.locator("canvas").first()).toBeVisible();
  await page.getByText("Citations", { exact: true }).click();
  await expect(page.getByText("PageRank", { exact: false })).toBeVisible();
  await page.getByText("Inspect evidence", { exact: true }).click();
  await expect(page.getByText(/retrieved [0-9]{4}-/)).toBeVisible();
  await page.getByLabel("Search literature").fill("traffic forecasting");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.locator("article").first()).toContainText(/traffic/i);
  await page.getByText("Research gaps", { exact: true }).click();
  await page
    .getByText(/Prepare proposal/)
    .first()
    .click();
  await page.getByText("Approve report", { exact: true }).click();
  const pending = page.waitForEvent("download");
  await page.getByText("Export report", { exact: true }).click();
  expect((await pending).suggestedFilename()).toBe("eureka.txt");
});

test("reader access, evidence verification and measured experiments", async ({
  page,
}) => {
  await page.goto("http://127.0.0.1:3000");
  await page.getByLabel("Workspace key").fill(process.env.READER_KEY!);
  await page.getByText("Open workspace", { exact: false }).click();
  await page.getByRole("button", { name: "Conflicts", exact: true }).click();
  const source = await page
    .getByLabel("Source paper")
    .locator("option")
    .first()
    .innerText();
  await page
    .getByPlaceholder("Exact excerpt from the indexed source")
    .fill(source);
  await page
    .getByPlaceholder("Claim to check against the excerpt")
    .fill(source);
  await page.getByRole("button", { name: "Verify citation" }).click();
  await expect(page.getByText(/excerpt located/)).toBeVisible({
    timeout: 20000,
  });
  await page.getByRole("button", { name: "Experiments", exact: true }).click();
  await expect(page.getByText(/MLflow FINISHED/)).toBeVisible();
});

test("search the archive and follow a reference", async ({ page }) => {
  test.skip(
    !process.env.REQUIRE_ARCHIVE,
    "Requires the optional Stanford snapshot",
  );
  await page.goto("http://127.0.0.1:3000");
  await page.getByLabel("Workspace key").fill(process.env.READER_KEY!);
  await page.getByText("Open workspace", { exact: false }).click();
  await page.getByRole("button", { name: "Archive", exact: true }).click();
  await expect(page.getByText(/50,000 titles/)).toBeVisible();
  await page.getByLabel("Search archive").fill("graph neural");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.locator("article h2").first()).toContainText(/neural/);
  await page.getByRole("button", { name: "Next" }).click();
  await expect(
    page.getByText("Page 2", { exact: false }).first(),
  ).toBeVisible();
  await page
    .getByRole("button", { name: /[1-9]\d* references/ })
    .first()
    .click();
  await expect(page.getByText(/References of/)).toBeVisible();
  await expect(page.locator("article").first()).toBeVisible();
});

test("theme survives a reload and Eureka goes home without losing the session", async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("http://127.0.0.1:3000");
  await page.getByLabel("Workspace key").fill(process.env.READER_KEY!);
  await page.getByText("Open workspace", { exact: false }).click();
  await page.getByRole("button", { name: "Zoom in" }).click();
  await page.getByRole("button", { name: "Fit", exact: true }).click();
  await page.getByLabel("Switch to dark mode").click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.getByLabel("Eureka home").click();
  await expect(
    page.getByRole("heading", { name: /Find your next/ }),
  ).toBeVisible();
  await page.getByText("Return to workspace", { exact: false }).click();
  await expect(page.locator("canvas").first()).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Workspace key")).toHaveValue("");
  await page.getByLabel("Switch to light mode").click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
});
