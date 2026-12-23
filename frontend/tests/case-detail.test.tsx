import { screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";
import { db, findCase, signIn } from "./mocks/db";
import { openApp } from "./render";

const pathOf = (customer: string) => `/cases/${findCase(customer).id}`;
const history = () => screen.getByRole("region", { name: "History" });
const timeline = () => within(screen.getByRole("list", { name: "Payment timeline" }));

describe("for staff", () => {
  beforeEach(() => {
    signIn("asha");
  });

  it("shows the complaint, and states what was not recorded", async () => {
    openApp(pathOf("Ramesh Kulkarni"));
    expect(
      await screen.findByText(
        "Paid ₹2,400 to the shop on Monday, money gone, shop says not received.",
      ),
    ).toBeVisible();
    const stops = timeline()
      .getAllByRole("heading")
      .map((heading) => heading.textContent);
    expect(stops).toEqual(["Debited", "No credit recorded", "No reversal recorded"]);
    expect(screen.getAllByText("Not built yet")).toHaveLength(2);
  });

  it("shows a failed credit and a later reversal", async () => {
    openApp(pathOf("Sunita Meshram"));
    expect(await screen.findByRole("heading", { name: "Credit failed" })).toBeVisible();
    expect(screen.getByRole("heading", { name: "Reversed" })).toBeVisible();
    expect(screen.getByText("9 days after the debit")).toBeVisible();
  });

  it("starts a case, which assigns it and adds to the history", async () => {
    const { user } = openApp(pathOf("Ramesh Kulkarni"));
    await user.click(await screen.findByRole("button", { name: "Start investigating" }));
    expect(await screen.findByText("Investigating")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Start investigating" })).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1 })).toHaveFocus();
    expect(await within(history()).findByText(/started investigating/)).toBeVisible();
    expect(findCase("Ramesh Kulkarni").assignee?.display_name).toBe("Asha Nair");
  });

  it("explains when someone else already started it, and shows the new status", async () => {
    const { user } = openApp(pathOf("Ramesh Kulkarni"));
    const button = await screen.findByRole("button", { name: "Start investigating" });
    findCase("Ramesh Kulkarni").status = "INVESTIGATING";
    await user.click(button);
    expect(await screen.findByRole("alert")).toHaveTextContent("The case was not started.");
    expect(await screen.findByText("Investigating")).toBeVisible();
  });

  it("finds a payment by exact amount and links it", async () => {
    const { user } = openApp(pathOf("Shalini Menon"));
    await user.click(await screen.findByRole("button", { name: "Find a payment" }));
    await user.click(screen.getByRole("button", { name: "Search payments" }));
    expect(screen.getByText("Enter a payment reference, an amount or a date.")).toBeVisible();

    const amount = screen.getByLabelText("Amount in rupees");
    await user.type(amount, "7.505");
    await user.click(screen.getByRole("button", { name: "Search payments" }));
    expect(amount).toHaveFocus();
    expect(amount).toBeInvalid();

    await user.clear(amount);
    await user.type(amount, "750.00{Enter}");
    expect(await screen.findByText("2 payments match")).toBeVisible();
    await user.click(screen.getByRole("button", { name: "Link payment 600000000201" }));

    expect(await screen.findByText(/600000000201 is now linked/)).toBeVisible();
    expect(screen.getByRole("heading", { name: "Payment" })).toHaveFocus();
    expect(await within(history()).findByText(/linked payment 600000000201/)).toBeVisible();
  });

  it("replaces a payment and records the old one", async () => {
    const { user } = openApp(pathOf("Ramesh Kulkarni"));
    await user.click(await screen.findByRole("button", { name: "Replace payment" }));
    await user.type(screen.getByLabelText("Payment reference"), "600000000203{Enter}");
    await user.click(await screen.findByRole("button", { name: /Use instead/ }));
    expect(
      await within(history()).findByText(/replaced payment 600000000123 with 600000000203/),
    ).toBeVisible();
    expect(screen.getByText(/reported a different reference, 600000000123/)).toBeVisible();
  });

  it("names the case that already holds a payment instead of offering it", async () => {
    const { user } = openApp(pathOf("Shalini Menon"));
    await user.click(await screen.findByRole("button", { name: "Find a payment" }));
    await user.type(screen.getByLabelText("Payment reference"), "600000000123{Enter}");
    expect(await screen.findByRole("link", { name: "RF-000123" })).toHaveAttribute(
      "href",
      pathOf("Ramesh Kulkarni"),
    );
    expect(screen.queryByRole("button", { name: /^Link/ })).not.toBeInTheDocument();
  });

  it("explains when another case took the payment after the search", async () => {
    const { user } = openApp(pathOf("Shalini Menon"));
    await user.click(await screen.findByRole("button", { name: "Find a payment" }));
    await user.type(screen.getByLabelText("Payment reference"), "600000000201{Enter}");
    const button = await screen.findByRole("button", { name: /^Link/ });
    const payment = db.payments.find(({ reference }) => reference === "600000000201");
    findCase("Devika Rajan").paymentId = payment?.id ?? null;
    await user.click(button);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "That payment is already linked to case RF-000127.",
    );
    expect(await screen.findByRole("link", { name: "RF-000127" })).toBeVisible();
  });

  it.each(["00000000-0000-4000-8003-ffffffffffff", "not-an-id"])(
    "says a case is not found for %s",
    async (id) => {
      openApp(`/cases/${id}`);
      expect(await screen.findByRole("heading", { name: "Case not found" })).toBeVisible();
    },
  );

  it("has its own message for an unknown page", async () => {
    openApp("/reports");
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeVisible();
  });
});

describe("for an approver", () => {
  beforeEach(() => {
    signIn("vikram");
  });

  it("shows everything and offers no changes", async () => {
    openApp(pathOf("Ramesh Kulkarni"));
    await screen.findByRole("heading", { name: "No credit recorded" });
    await waitFor(() => {
      expect(history()).toHaveTextContent("opened the case");
    });
    expect(screen.getAllByRole("button").map((button) => button.textContent)).toEqual([
      "Staff",
      "Approver",
    ]);
    expect(screen.queryByRole("link", { name: "New case" })).not.toBeInTheDocument();
  });

  it("cannot open the new case page", async () => {
    openApp("/cases/new");
    expect(await screen.findByRole("heading", { name: "You cannot open cases" })).toBeVisible();
    expect(screen.queryByLabelText("Complaint")).not.toBeInTheDocument();
  });
});
