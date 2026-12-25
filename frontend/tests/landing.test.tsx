import { act, fireEvent, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { openApp } from "./render";

afterEach(() => {
  vi.useRealTimers();
});

it("shows a visitor what a late refund costs, and leads into the app", async () => {
  const { user, address } = openApp("/");
  expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("The money left.");
  const owed = () => within(screen.getByRole("region", { name: "Refund" }));
  expect(owed().getByText("₹2,800.00")).toBeVisible();

  await user.click(screen.getByRole("radio", { name: "22 Dec" }));
  expect(owed().queryByText("₹2,800.00")).not.toBeInTheDocument();
  expect(screen.getByText("4 days left")).toBeVisible();

  await user.click(within(screen.getByRole("main")).getByRole("link", { name: "Open the desk" }));
  expect(await screen.findByRole("heading", { name: "Cases" })).toBeVisible();
  expect(address()).toBe("/cases");
});

it("shows how far a case can go, and where the building stops", async () => {
  openApp("/");
  const progress = await screen.findByRole("region", { name: "How far it goes today" });
  const steps = within(progress).getAllByRole("listitem");
  expect(steps.map((step) => /Not built yet/.test(step.textContent))).toEqual([
    false,
    false,
    false,
    true,
    true,
  ]);
});

function wait(ms: number) {
  act(() => {
    vi.advanceTimersByTime(ms);
  });
}

const current = () => screen.getByRole("button", { current: "step" });

it("plays the process to its unbuilt last step, then offers a replay", () => {
  vi.useFakeTimers();
  openApp("/");
  fireEvent.click(screen.getByRole("button", { name: "Play" }));
  expect(current()).toHaveTextContent("Rohan pays the shop");
  for (let step = 0; step < 7; step += 1) wait(5000);
  expect(current()).toHaveTextContent("A second person approves it");
  expect(screen.getByText(/This step is not built yet/)).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Replay" }));
  expect(current()).toHaveTextContent("Rohan pays the shop");
});

it("stops on a step the visitor chooses", () => {
  vi.useFakeTimers();
  openApp("/");
  fireEvent.click(screen.getByRole("button", { name: "Play" }));
  fireEvent.click(screen.getByRole("button", { name: /The rules work out/ }));
  wait(20_000);
  expect(current()).toHaveTextContent("The rules work out what is owed");
  expect(screen.getByText("₹2,400.00 back, plus ₹400.00 for 4 late days.")).toBeVisible();
});
