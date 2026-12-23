import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter } from "react-router";
import "@/styles/index.css";
import { App } from "./App";
import { createQueryClient } from "./query-client";
import { routes } from "./routes";

if (import.meta.env.MODE === "mock") {
  const { startMocks } = await import("../../tests/mocks/browser");
  await startMocks();
}

const root = document.getElementById("root");
if (!root) throw new Error("The page has no #root element.");

createRoot(root).render(
  <StrictMode>
    <App client={createQueryClient()} router={createBrowserRouter(routes)} />
  </StrictMode>,
);
