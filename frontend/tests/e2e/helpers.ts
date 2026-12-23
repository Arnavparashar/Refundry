import { expect, type Page } from "@playwright/test";

/** Arrives as any visitor does, then switches role if needed. */
export async function enter(page: Page, role: "Staff" | "Approver") {
  await page.goto("/cases");
  await expect(page.getByRole("heading", { name: "Cases", exact: true })).toBeVisible();
  const button = page.getByRole("button", { name: role, exact: true });
  await button.click();
  await expect(button).toHaveAttribute("aria-pressed", "true");
}

/** Opens the only case that matches a search, such as its reported payment reference. */
export async function openCase(page: Page, search: string) {
  await page.goto(`/cases?q=${encodeURIComponent(search)}`);
  await page.getByRole("link", { name: /^RF-\d+$/ }).click();
  await expect(page.getByRole("heading", { level: 1, name: /^RF-\d+/ })).toBeVisible();
}

export function caseIdOf(page: Page): string {
  return new URL(page.url()).pathname.replace("/cases/", "");
}

/** Sends a change from inside the page, with its own session and CSRF token, past the screens. */
export function postFromPage(page: Page, path: string, body?: object) {
  return page.evaluate(
    async ([path, body]) => {
      const me = await fetch("/api/v1/auth/me");
      const { csrf_token } = (await me.json()) as { csrf_token: string };
      const response = await fetch(`/api/v1${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf_token },
        body: body ? JSON.stringify(body) : null,
      });
      const reply = (await response.json()) as { error?: { code: string } };
      return { status: response.status, code: reply.error?.code };
    },
    [path, body] as const,
  );
}

export function paymentIdOf(page: Page, reference: string): Promise<string> {
  return page.evaluate(async (reference) => {
    const response = await fetch(`/api/v1/payments?reference=${reference}`);
    const { items } = (await response.json()) as { items: { id: string }[] };
    if (!items[0]) throw new Error(`Payment ${reference} was not seeded.`);
    return items[0].id;
  }, reference);
}
