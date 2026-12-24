import { screen, waitFor, within } from "@testing-library/react";
import { http } from "msw/http";
import { beforeEach, expect, it } from "vitest";
import { db, signIn } from "./mocks/db";
import { fail } from "./mocks/replies";
import { openApp } from "./render";
import { server } from "./setup";

beforeEach(() => {
  signIn("asha");
});

const rows = () => within(screen.getByRole("table")).getAllByRole("row").slice(1);

it("shows each case with its amount, or says no payment is linked", async () => {
  openApp("/cases?sort=created_at&order=desc");
  const ramesh = (await screen.findByText("Ramesh Kulkarni")).closest("tr");
  expect(ramesh).toHaveTextContent(/RF-000123.*₹2,400\.00₹2,400\.003 days left.*New.*Unassigned/);
  expect(screen.getByText("Devika Rajan").closest("tr")).toHaveTextContent("No payment linked");
  expect(screen.getByText("27 cases")).toBeVisible();
  expect(rows()).toHaveLength(25);
});

it("reads filters, sort and page from the address", async () => {
  openApp("/cases?status=INVESTIGATING&sort=customer_name&order=asc");
  await screen.findByRole("table");
  expect(screen.getByRole("checkbox", { name: "Investigating" })).toBeChecked();
  expect(screen.getByRole("checkbox", { name: "New" })).not.toBeChecked();
  expect(screen.getByRole("columnheader", { name: "Customer" })).toHaveAttribute(
    "aria-sort",
    "ascending",
  );
  expect(rows()[0]).toHaveTextContent("Arvind Kale");
});

it("writes filters to the address, resets the page, and Back undoes them", async () => {
  const { user, address, router } = openApp("/cases?page=2");
  await screen.findByText("Page 2 of 2");
  await user.click(screen.getByRole("checkbox", { name: "New" }));
  expect(address()).toBe("/cases?status=NEW");
  await user.click(screen.getByRole("checkbox", { name: "Investigating" }));
  expect(address()).toBe("/cases?status=NEW&status=INVESTIGATING");

  await user.type(screen.getByRole("searchbox"), "ramesh");
  await waitFor(() => {
    expect(address()).toBe("/cases?q=ramesh&status=NEW&status=INVESTIGATING");
  });
  expect(await screen.findByText("1 case")).toBeVisible();

  await router.navigate(-1);
  await waitFor(() => {
    expect(screen.getByRole("searchbox")).toHaveValue("");
  });
  expect(address()).toBe("/cases?status=NEW");
});

it("sorts from the column headings", async () => {
  const { user, address } = openApp("/cases");
  await screen.findByRole("table");
  expect(screen.getByRole("columnheader", { name: "Deadline" })).toHaveAttribute(
    "aria-sort",
    "ascending",
  );
  await user.click(screen.getByRole("button", { name: "Age" }));
  expect(address()).toBe("/cases?sort=created_at&order=desc");
  // Newest first means the smallest age first.
  expect(screen.getByRole("columnheader", { name: "Age" })).toHaveAttribute(
    "aria-sort",
    "ascending",
  );
  await user.click(screen.getByRole("button", { name: "Case" }));
  expect(address()).toBe("/cases?sort=reference&order=asc");
});

it("shows one group of cases at a time, with a count for each", async () => {
  const { user, address } = openApp("/cases?page=2");
  await screen.findByText("Page 2 of 2");
  const group = screen.getByRole("button", { name: /No payment linked/ });
  const count = Number(/\d+/.exec(group.textContent)?.[0]);
  expect(count).toBeGreaterThan(0);
  await user.click(group);
  expect(address()).toBe("/cases?group=NO_PAYMENT");
  await waitFor(() => {
    expect(rows()).toHaveLength(count);
  });
  expect(group).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByRole("button", { name: "27 All cases" })).toBeVisible();
  for (const row of rows()) expect(row).toHaveTextContent("No payment linked");
});

it("returns to the filtered list from a case", async () => {
  const { user, address } = openApp("/cases?q=ramesh");
  await user.click(await screen.findByRole("link", { name: "RF-000123" }));
  await user.click(await screen.findByRole("link", { name: "All cases" }));
  expect(address()).toBe("/cases?q=ramesh");
});

it("says so when nothing matches, and clears the search", async () => {
  const { user, address } = openApp("/cases?q=nobody&status=NEW");
  await screen.findByText("No cases match this search.");
  await user.click(screen.getByRole("button", { name: "Clear search and filters" }));
  expect(await screen.findByText("27 cases")).toBeVisible();
  expect(screen.getByRole("searchbox")).toHaveValue("");
  expect(address()).toBe("/cases");
});

it("says so when there are no cases at all, or none on this page", async () => {
  const { router } = openApp("/cases?page=9");
  expect(await screen.findByText("There is nothing on this page.")).toBeVisible();
  db.cases = [];
  await router.navigate("/cases");
  expect(await screen.findByText("There are no cases yet.")).toBeVisible();
});

it("shows a failure with its request ID and recovers on retry", async () => {
  server.use(
    http.get("/api/v1/cases", () => fail("INTERNAL_ERROR", "Something went wrong."), {
      once: true,
    }),
  );
  const { user } = openApp("/cases");
  expect(await screen.findByRole("alert")).toHaveTextContent(/could not be loaded.*Request ID \S+/);
  await user.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByRole("table")).toBeVisible();
});
