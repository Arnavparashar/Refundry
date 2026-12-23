import { expect, test } from "@playwright/test";
import { caseIdOf, openCase, paymentIdOf, postFromPage, signIn, submitSignIn } from "./helpers";

test("an approver can read cases but not change them", async ({ page }) => {
  await signIn(page, "vikram");
  await expect(page.getByRole("link", { name: /^RF-\d+$/ }).first()).toBeVisible();
  await expect(page.getByRole("link", { name: "New case" })).toHaveCount(0);

  // A new case with no payment, where staff could both start and link.
  await openCase(page, "600000000001");
  const main = page.getByRole("main");
  await expect(main.getByText("No payment linked")).toBeVisible();
  await expect(main.getByRole("button")).toHaveCount(0);
  const path = `/cases/${caseIdOf(page)}`;

  const refused = { status: 403, code: "FORBIDDEN" };
  const newCase = { customer_name: "Approver Attempt", complaint: "This must not be saved." };
  const link = { payment_id: await paymentIdOf(page, "635012340021") };
  expect(await postFromPage(page, "/cases", newCase)).toEqual(refused);
  expect(await postFromPage(page, `${path}/start`)).toEqual(refused);
  expect(await postFromPage(page, `${path}/payment`, link)).toEqual(refused);

  await page.reload();
  await expect(main.getByText("New", { exact: true })).toBeVisible();
  await expect(main.getByText("No payment linked")).toBeVisible();
  await page.goto("/cases?q=Approver+Attempt");
  await expect(page.getByText("No cases match this search.")).toBeVisible();

  await page.goto("/cases/new");
  await expect(page.getByRole("heading", { name: "You cannot open cases" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Open case" })).toHaveCount(0);
});

test("a case needs a session, before signing in and after signing out", async ({
  page,
  context,
  request,
}) => {
  await signIn(page, "asha");
  await openCase(page, "635412340018");
  const address = page.url();
  const caseApi = `/api/v1/cases/${caseIdOf(page)}`;
  const complaint = page.getByText("Paid ₹7,999 for books.");
  await expect(complaint).toBeVisible();

  // Leaving the page first ends any request it still had open.
  await page.goto("about:blank");
  await context.clearCookies();
  const caseReplies: number[] = [];
  page.on("response", (response) => {
    if (response.url().includes("/api/v1/cases")) caseReplies.push(response.status());
  });
  await page.goto(address);
  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  await expect(complaint).toHaveCount(0);
  expect(caseReplies.filter((status) => status !== 401)).toEqual([]);

  // `request` has no cookies of its own.
  for (const path of [caseApi, `${caseApi}/events`]) {
    const reply = await request.get(path);
    expect(reply.status()).toBe(401);
    expect(await reply.json()).toMatchObject({ error: { code: "NOT_AUTHENTICATED" } });
  }

  await submitSignIn(page, "asha");
  await expect(complaint).toBeVisible();
  expect(page.url()).toBe(address);

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL("/login");
  await page.goBack();
  await expect(page).toHaveURL(/\/login\?next=/);
  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  await expect(complaint).toHaveCount(0);
});
