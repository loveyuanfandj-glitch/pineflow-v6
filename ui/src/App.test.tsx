import { render, screen, waitFor } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { App } from "./App";

// Validates the control surface remains useful when the API is offline by showing an explicit presentation dataset.
test("renders the operations overview with the documented fallback dataset", async () => {
  vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));

  render(<App />);

  expect(screen.getByRole("heading", { name: "Execution overview" })).toBeInTheDocument();
  await waitFor(() => expect(screen.getByTestId("data-source")).toHaveTextContent("PRESENTATION DATA"));
  expect(screen.getAllByText("BTCUSDT").length).toBeGreaterThan(0);
  expect(screen.getByRole("button", { name: "Replay signal" })).toBeEnabled();
});
