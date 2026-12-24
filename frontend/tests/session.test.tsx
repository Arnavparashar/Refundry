import { screen, waitFor, within } from "@testing-library/react";
import { http, HttpResponse } from "msw/http";
import { expect, it } from "vitest";
import { db, signIn } from "./mocks/db";
import { fail } from "./mocks/replies";
import { openApp } from "./render";
import { server } from "./setup";

const viewAs = async (name: string) =>
  within(await screen.findByRole("group", { name: "View as" })).getByRole("button", { name });

it("lets a new visitor straight in as staff, on the page they asked for", async () => {
  const { address } = openApp("/cases?status=NEW");
  expect(await screen.findByRole("heading", { name: "Cases" })).toBeVisible();
  expect(address()).toBe("/cases?status=NEW");
  expect(await viewAs("Staff")).toHaveAttribute("aria-pressed", "true");
});

it("switches to approver and back without leaving the page", async () => {
  const { user, address } = openApp("/cases");
  expect(await screen.findByRole("link", { name: "New case" })).toBeVisible();
  await user.click(await viewAs("Approver"));
  await waitFor(() => {
    expect(screen.queryByRole("link", { name: "New case" })).not.toBeInTheDocument();
  });
  expect(await viewAs("Approver")).toHaveAttribute("aria-pressed", "true");
  expect(await screen.findByRole("link", { name: "RF-000123" })).toBeVisible();
  await user.click(await viewAs("Staff"));
  expect(await screen.findByRole("link", { name: "New case" })).toBeVisible();
  expect(address()).toBe("/cases");
});

it("renews an ended session in the same role and loads the page", async () => {
  signIn("vikram");
  const { user } = openApp("/cases");
  await screen.findByRole("link", { name: "RF-000123" });
  db.user = null;
  await user.click(screen.getByRole("link", { name: "RF-000123" }));
  expect(await screen.findByRole("heading", { level: 1, name: /RF-000123/ })).toBeVisible();
  expect(await viewAs("Approver")).toHaveAttribute("aria-pressed", "true");
});

it("asks for cookies instead of starting sessions for ever", async () => {
  let started = 0;
  server.use(
    http.get("/api/v1/auth/me", () => fail("NOT_AUTHENTICATED", "Your session has ended.")),
    http.post("/api/v1/auth/demo", () => {
      started += 1;
      return HttpResponse.json({});
    }),
  );
  openApp("/cases");
  expect(await screen.findByRole("alert")).toHaveTextContent("blocking cookies");
  expect(started).toBe(1);
});

it("says so when the demo is closed", async () => {
  server.use(http.post("/api/v1/auth/demo", () => fail("NOT_FOUND", "The demo is not open.")));
  openApp("/cases");
  expect(await screen.findByRole("alert")).toHaveTextContent("The demo is not open.");
});

it("shows an error and can try again when the session cannot be checked", async () => {
  server.use(
    http.get("/api/v1/auth/me", () => fail("INTERNAL_ERROR", "Something went wrong."), {
      once: true,
    }),
  );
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

it("says to wait when a visitor asks for too much, and offers another try", async () => {
  server.use(
    http.get(
      "/api/v1/cases",
      () => fail("TOO_MANY_REQUESTS", "Too many requests. Wait a minute."),
      {
        once: true,
      },
    ),
  );
  const { user } = openApp("/cases");
  expect(await screen.findByRole("alert")).toHaveTextContent("Too many requests.");
  await user.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByRole("link", { name: "RF-000123" })).toBeVisible();
});

it("waits for a sleeping server, and says why it is slow", async () => {
  let asked = 0;
  server.use(
    http.get("/api/v1/auth/me", () => {
      asked += 1;
      if (asked === 1) return new HttpResponse(null, { status: 502 });
      if (asked === 2) return HttpResponse.html("<p>Starting</p>");
      return undefined;
    }),
  );
  openApp("/cases", { starting: { retries: 5, delay: 1_800 } });
  expect(await screen.findByText("Opening the desk…")).toBeVisible();
  expect(
    await screen.findByRole("heading", { name: "Starting the demo" }, { timeout: 3_500 }),
  ).toBeVisible();
  expect(screen.getByRole("region", { name: "Follow one payment" })).toBeVisible();
  expect(await screen.findByRole("heading", { name: "Cases" }, { timeout: 3_000 })).toBeVisible();
}, 10_000);
