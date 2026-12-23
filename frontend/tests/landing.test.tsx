import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw/http";
import { expect, it } from "vitest";
import { signIn } from "./mocks/db";
import { openApp } from "./render";
import { server } from "./setup";

it("shows a visitor what a late refund costs, and leads to sign-in", async () => {
  const { user, address } = openApp("/");
  expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("The money left.");
  expect(screen.getByText("₹2,800.00")).toBeVisible();

  await user.click(screen.getByRole("radio", { name: "22 Dec" }));
  expect(screen.queryByText("₹2,800.00")).not.toBeInTheDocument();
  expect(screen.getByText("4 days left")).toBeVisible();

  await user.click(screen.getByRole("link", { name: "Sign in to the desk" }));
  expect(await screen.findByLabelText("Username")).toBeVisible();
  expect(address()).toBe("/login");
});

it("sends someone already signed in to their cases", async () => {
  signIn("asha");
  const { address } = openApp("/");
  expect(await screen.findByRole("heading", { name: "Cases" })).toBeVisible();
  expect(address()).toBe("/cases");
});

it("still shows when the server cannot be reached", async () => {
  server.use(http.get("/api/v1/auth/me", () => HttpResponse.error()));
  openApp("/");
  expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("It never arrived.");
});
