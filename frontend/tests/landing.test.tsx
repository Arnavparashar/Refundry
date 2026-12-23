import { screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { openApp } from "./render";

it("shows a visitor what a late refund costs, and leads into the app", async () => {
  const { user, address } = openApp("/");
  expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("The money left.");
  expect(screen.getByText("₹2,800.00")).toBeVisible();

  await user.click(screen.getByRole("radio", { name: "22 Dec" }));
  expect(screen.queryByText("₹2,800.00")).not.toBeInTheDocument();
  expect(screen.getByText("4 days left")).toBeVisible();

  await user.click(within(screen.getByRole("main")).getByRole("link", { name: "Open the desk" }));
  expect(await screen.findByRole("heading", { name: "Cases" })).toBeVisible();
  expect(address()).toBe("/cases");
});
