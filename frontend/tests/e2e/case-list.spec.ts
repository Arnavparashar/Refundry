import { expect, test, type Page } from "@playwright/test";
import { openCase, signIn } from "./helpers";

test("search and status filter are kept in the address", async ({ page }) => {
  await signIn(page, "asha");
  const search = page.getByRole("searchbox", { name: /^Search cases/ });
  const investigating = page.getByRole("checkbox", { name: "Investigating" });

  await search.fill("Namuna");
  await expect(page).toHaveURL("/cases?q=Namuna");
  await expect(page.getByText("9 cases", { exact: true })).toBeVisible();
  // Not check(): the box follows the address, so it is ticked a moment after the click.
  await investigating.click();

  async function expectFiltered() {
    await expect(page).toHaveURL("/cases?q=Namuna&status=INVESTIGATING");
    await expect(search).toHaveValue("Namuna");
    await expect(investigating).toBeChecked();
    await expect(page.getByText("5 cases", { exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: /^RF-\d+$/ })).toHaveCount(5);
  }
  await expectFiltered();
  await page.reload();
  await expectFiltered();

  await page
    .getByRole("link", { name: /^RF-\d+$/ })
    .first()
    .click();
  await expect(page.getByRole("heading", { level: 1, name: /^RF-\d+/ })).toBeVisible();
  await page.goBack();
  await expectFiltered();

  await page.goBack();
  await expect(page).toHaveURL("/cases?q=Namuna");
  await expect(search).toHaveValue("Namuna");
  await expect(investigating).not.toBeChecked();
  await expect(page.getByText("9 cases", { exact: true })).toBeVisible();
});

test.describe("on a phone", () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });

  async function expectNoSidewaysScroll(page: Page) {
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  }

  test("the list and a case fit, with the main action in reach", async ({ page }) => {
    await signIn(page, "asha");
    await expect(page.getByRole("link", { name: /^RF-\d+$/ }).first()).toBeVisible();
    await expectNoSidewaysScroll(page);
    const newCase = page.getByRole("link", { name: "New case" });
    await expect(newCase).toBeInViewport({ ratio: 1 });
    await newCase.tap({ trial: true });

    await openCase(page, "635512340001");
    await expect(page.getByRole("list", { name: "Payment timeline" })).toBeVisible();
    await expectNoSidewaysScroll(page);
    // A trial tap checks that nothing covers the button, without starting the case.
    const start = page.getByRole("button", { name: "Start investigating" });
    await expect(start).toBeInViewport({ ratio: 1 });
    await start.tap({ trial: true });

    await page.getByRole("button", { name: "Replace payment" }).tap();
    await expect(page.getByRole("button", { name: "Search payments" })).toBeVisible();
    await expectNoSidewaysScroll(page);
  });
});
