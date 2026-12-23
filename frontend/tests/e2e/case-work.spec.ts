import { expect, test } from "@playwright/test";
import { caseIdOf, openCase, paymentIdOf, postFromPage, signIn } from "./helpers";

test("staff open a case, link its payment and start investigating", async ({ page }) => {
  await signIn(page, "meera");
  await page.getByRole("link", { name: "New case" }).click();
  await page.getByLabel("Customer name").fill("Tara Example");
  await page.getByLabel("Complaint").fill("Bus ticket payment of 1,499 failed but I was charged.");
  await page.getByRole("button", { name: "Open case" }).click();

  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/^RF-\d{6} Tara Example$/);
  await expect(page.getByText("No payment linked")).toBeVisible();

  await page.getByRole("button", { name: "Find a payment" }).click();
  await page.getByLabel("Amount in rupees").fill("1,499");
  await page.getByRole("button", { name: "Search payments" }).click();
  await expect(page.getByText("1 payment matches")).toBeVisible();
  await page.getByRole("button", { name: "Link payment 635512340023" }).click();
  await expect(page.getByText("Payment 635512340023 is now linked to this case.")).toBeVisible();

  await page.getByRole("button", { name: "Start investigating" }).click();

  const history = page.getByRole("region", { name: "History" }).getByRole("listitem");
  async function expectAllDone() {
    await expect(page.getByRole("main").getByText("Investigating", { exact: true })).toBeVisible();
    await expect(page.getByText(/^Assignee\s*Meera Nair$/)).toBeVisible();
    await expect(page.getByRole("button", { name: "Start investigating" })).toHaveCount(0);
    await expect(page.getByRole("region", { name: "Payment" })).toContainText("₹1,499.00");
    await expect(history).toHaveCount(3);
    for (const line of [
      "Meera Nair opened the case with no payment reference.",
      "Meera Nair linked payment 635512340023.",
      "Meera Nair started investigating.",
    ]) {
      await expect(history.filter({ hasText: line })).toHaveCount(1);
    }
  }
  await expectAllDone();
  await page.reload();
  await expectAllDone();
});

test("a payment held by another case cannot be linked", async ({ page }) => {
  const held = "633912340009";
  await signIn(page, "asha");
  await openCase(page, held);
  const holder = /^RF-\d+/.exec(await page.getByRole("heading", { level: 1 }).innerText())?.[0];
  if (!holder) throw new Error("The holding case has no reference.");

  await openCase(page, "Zoya Kalpanik");
  await page.getByRole("button", { name: "Find a payment" }).click();
  await page.getByLabel("Payment reference").fill(held);
  await page.getByRole("button", { name: "Search payments" }).click();
  await expect(page.getByText(`Held by ${holder}`)).toBeVisible();
  await expect(page.getByRole("button", { name: `Link payment ${held}` })).toHaveCount(0);

  const body = { payment_id: await paymentIdOf(page, held) };
  expect(await postFromPage(page, `/cases/${caseIdOf(page)}/payment`, body)).toEqual({
    status: 409,
    code: "PAYMENT_ALREADY_LINKED",
  });
  await page.reload();
  await expect(page.getByText("No payment linked")).toBeVisible();

  await page.getByRole("link", { name: "New case" }).click();
  await page.getByLabel("Customer name").fill("Second Claimant");
  await page.getByLabel("Complaint").fill("The bookshop never got my money.");
  await page.getByLabel("Payment reference (optional)").fill(held);
  await page.getByRole("button", { name: "Open case" }).click();
  await expect(page.getByRole("alert")).toContainText(`already linked to case ${holder}`);
  await page.getByRole("link", { name: `Continue in ${holder}` }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText(holder);
});

test("a Hindi complaint is shown as the customer wrote it", async ({ page }) => {
  await signIn(page, "asha");
  await openCase(page, "634312340019");
  const complaint = page.getByText("मैंने दुकान पर 560 रुपये दिए थे, पैसे कट गए पर दुकानदार को नहीं मिले।", {
    exact: true,
  });
  await expect(complaint).toBeVisible();
  await expect(complaint).toHaveAttribute("lang", "hi");
});

test("a stuck payment shows its debit, failed credit and missing reversal", async ({ page }) => {
  await signIn(page, "asha");
  await openCase(page, "635512340001");

  const stops = page.getByRole("list", { name: "Payment timeline" }).getByRole("listitem");
  await expect(stops).toHaveCount(3);
  await expect(stops.nth(0)).toContainText("Debited");
  await expect(stops.nth(0)).toContainText("₹2,400.00");
  await expect(stops.nth(0)).toContainText("21 Dec 2026, 11:20 am");
  await expect(stops.nth(1)).toContainText("Credit failed");
  await expect(stops.nth(1)).toContainText("₹2,400.00 attempted, failed");
  await expect(stops.nth(2)).toContainText("No reversal recorded");
  await expect(stops.nth(2)).not.toContainText(/[₹\d]/);

  for (const name of ["Approval", "Complaint reading"]) {
    const panel = page.getByRole("region", { name, exact: true });
    await expect(panel).toContainText("Not built yet");
    await expect(panel).not.toContainText(/[₹\d]/);
  }
});

test("a case shows what its payment is owed", async ({ page }) => {
  await signIn(page, "asha");
  const refund = page.getByRole("region", { name: "Refund", exact: true });

  // To a person: paid on 8 December, due on the 9th, reversed on the 12th.
  await openCase(page, "634212340008");
  await expect(refund).toContainText("reversed on 12 Dec 2026");
  await expect(refund.getByRole("definition")).toHaveText([
    "Already returned",
    "₹300.00",
    "9 Dec 2026",
    "3",
  ]);

  // Not reversed, so the compensation depends on the day this runs. The deadline does not.
  await openCase(page, "635512340001");
  await expect(refund).toContainText("₹2,400.00");
  await expect(refund).toContainText("26 Dec 2026");
});
