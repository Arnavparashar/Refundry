import { screen, waitFor } from "@testing-library/react";
import { http } from "msw/http";
import { beforeEach, expect, it } from "vitest";
import { checkNewCase } from "@/features/cases/new-case-form";
import { db, signIn } from "./mocks/db";
import { invalid } from "./mocks/replies";
import { openApp } from "./render";
import { server } from "./setup";

beforeEach(() => {
  signIn("asha");
});

async function fill(reference = "") {
  const app = openApp("/cases/new");
  await app.user.type(await screen.findByLabelText("Customer name"), "Lata Bhosale");
  await app.user.type(screen.getByLabelText("Complaint"), "Money left, shop got nothing.");
  if (reference) {
    await app.user.type(screen.getByLabelText("Payment reference (optional)"), reference);
  }
  await app.user.click(screen.getByRole("button", { name: "Open case" }));
  return app;
}

it("uses the contract's limits", () => {
  const form = { customer_name: "Lata", complaint: "x".repeat(4000), payment_reference: "" };
  expect(checkNewCase(form)).toEqual({});
  expect(checkNewCase({ ...form, customer_name: " L " }).customer_name).toMatch("at least 2");
  expect(checkNewCase({ ...form, customer_name: "L".repeat(121) }).customer_name).toMatch("120");
  expect(checkNewCase({ ...form, complaint: "too short" }).complaint).toMatch("at least 10");
  expect(checkNewCase({ ...form, complaint: "x".repeat(4001) }).complaint).toMatch("1 over");
  expect(checkNewCase({ ...form, payment_reference: "123" }).payment_reference).toMatch("12-digit");
  // Ten emoji are ten characters to the server, though JavaScript counts twenty.
  expect(checkNewCase({ ...form, complaint: "😀".repeat(9) }).complaint).toMatch("at least 10");
});

it("puts each problem on its field and moves to the first", async () => {
  const { user } = openApp("/cases/new");
  await user.click(await screen.findByRole("button", { name: "Open case" }));
  const name = screen.getByLabelText("Customer name");
  expect(name).toHaveFocus();
  expect(name).toHaveAccessibleDescription("Enter the customer's name.");
  expect(screen.getByLabelText("Complaint")).toBeInvalid();
  expect(db.cases).toHaveLength(27);
});

it("opens the case and links a matching payment", async () => {
  const { address } = await fill("6000 0000 0203");
  const heading = await screen.findByRole("heading", { name: "RF-000128 Lata Bhosale" });
  // Focus moves just after the heading appears.
  await waitFor(() => {
    expect(heading).toHaveFocus();
  });
  expect(address()).toMatch(/^\/cases\/[0-9a-f-]{36}$/);
  expect(screen.getByRole("heading", { name: "Debited" })).toBeVisible();
});

it("still opens the case when the reference matches nothing, and says so", async () => {
  await fill("999999999999");
  expect(
    await screen.findByText(/reported reference 999999999999, which matched no payment/),
  ).toBeVisible();
});

it("shows which case holds the payment and links to it", async () => {
  await fill("600000000123");
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "That payment is already linked to case RF-000123.",
  );
  expect(await screen.findByRole("link", { name: "Continue in RF-000123" })).toBeVisible();
  expect(screen.getByLabelText("Customer name")).toHaveValue("Lata Bhosale");
});

it("puts the server's field problems on their fields", async () => {
  server.use(
    http.post("/api/v1/cases", () =>
      invalid([{ field: "complaint", message: "Remove the unsupported characters." }]),
    ),
  );
  await fill();
  const complaint = screen.getByLabelText("Complaint");
  expect(await screen.findByText("Remove the unsupported characters.")).toBeVisible();
  expect(complaint).toHaveFocus();
  expect(complaint).toBeInvalid();
});

it("keeps what was written when the session ends, and opens the case on the next try", async () => {
  const { user, address } = openApp("/cases/new");
  await user.type(await screen.findByLabelText("Complaint"), "Money left, shop got nothing.");
  await user.type(screen.getByLabelText("Customer name"), "Lata Bhosale");
  db.user = null;
  await user.click(screen.getByRole("button", { name: "Open case" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Your session has ended.");
  expect(screen.getByLabelText("Complaint")).toHaveValue("Money left, shop got nothing.");

  await waitFor(() => {
    expect(db.user).not.toBeNull();
  });
  await user.click(screen.getByRole("button", { name: "Open case" }));
  expect(await screen.findByRole("heading", { level: 1, name: /Lata Bhosale/ })).toBeVisible();
  expect(address()).not.toBe("/cases/new");
});
