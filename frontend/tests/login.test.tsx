import { screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw/http";
import { expect, it } from "vitest";
import { db, signIn } from "./mocks/db";
import { fail } from "./mocks/replies";
import { openApp } from "./render";
import { server } from "./setup";

type User = ReturnType<typeof openApp>["user"];

async function submit(user: User, username: string, password: string) {
  const name = await screen.findByLabelText("Username");
  await user.clear(name);
  await user.type(name, username);
  await user.type(screen.getByLabelText("Password"), password);
  await user.click(screen.getByRole("button", { name: "Sign in" }));
}

it("returns to the page first asked for", async () => {
  const { user, address } = openApp("/cases?status=NEW");
  await submit(user, "asha", "demo");
  const heading = await screen.findByRole("heading", { name: "Cases" });
  // Focus moves just after the heading appears.
  await waitFor(() => {
    expect(heading).toHaveFocus();
  });
  expect(address()).toBe("/cases?status=NEW");
  expect(document.title).toBe("Cases | Refundry");
});

it("ignores a return address on another site", async () => {
  const { user, address } = openApp("/login?next=//evil.example/cases");
  await submit(user, "asha", "demo");
  await screen.findByRole("heading", { name: "Cases" });
  expect(address()).toBe("/cases");
});

it("asks for missing details without calling the server", async () => {
  const { user } = openApp("/login");
  await user.click(await screen.findByRole("button", { name: "Sign in" }));
  expect(screen.getByLabelText("Username")).toHaveFocus();
  expect(screen.getByLabelText("Username")).toHaveAccessibleDescription("Enter your username.");
});

it("explains a wrong password, then a lockout with the time to wait", async () => {
  const { user } = openApp("/login");
  await submit(user, "asha", "wrong");
  expect(await screen.findByRole("alert")).toHaveTextContent("do not match");
  expect(screen.getByLabelText("Password")).toHaveValue("");

  const recently = Date.now() - 4.5 * 60_000;
  db.failures.asha = Array.from({ length: 5 }, () => recently);
  await submit(user, "asha", "demo");
  expect(await screen.findByText(/Try again in 11 minutes/)).toBeVisible();
});

it("shows the login page when the session ends, and drops the old session", async () => {
  signIn("asha");
  const { user, address } = openApp("/cases");
  await screen.findByRole("link", { name: "RF-000127" });
  db.user = null;
  await user.click(screen.getByRole("link", { name: "RF-000127" }));
  expect(await screen.findByLabelText("Username")).toBeVisible();
  expect(address()).toMatch(/^\/login\?next=%2Fcases%2F/);
});

it("signs out, and the next person starts at the case list", async () => {
  signIn("asha");
  const { user, address } = openApp("/cases/new");
  await user.click(await screen.findByRole("button", { name: "Sign out" }));
  await screen.findByLabelText("Username");
  expect(address()).toBe("/login");
  await waitFor(() => {
    expect(db.user).toBeNull();
  });
  await submit(user, "vikram", "demo");
  await screen.findByRole("heading", { name: "Cases" });
  expect(address()).toBe("/cases");
});

it("shows an error, not the login page, when the session cannot be checked", async () => {
  server.use(
    http.get("/api/v1/auth/me", () => fail("INTERNAL_ERROR", "Something went wrong."), {
      once: true,
    }),
  );
  signIn("asha");
  const { user } = openApp("/cases");
  expect(await screen.findByRole("alert")).toHaveTextContent(/Request ID \S+/);
  await user.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByRole("heading", { name: "Cases" })).toBeVisible();
});

it("copes with a reply that is not from the API", async () => {
  server.use(http.get("/api/v1/auth/me", () => new HttpResponse(null, { status: 502 })));
  openApp("/cases");
  expect(await screen.findByRole("alert")).toHaveTextContent("did not answer as expected");
});
