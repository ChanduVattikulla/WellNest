import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { App } from "../src/app/App";

describe("App Phase 1 foundation", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders connected health status from backend response", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({ status: "ok", database: "connected", environment: "test" }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    render(<App />);

    expect(screen.getByText("WellNest")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("API Status: ok")).toBeInTheDocument();
      expect(screen.getByText("Database: connected")).toBeInTheDocument();
    });
  });

  it("renders error alert when backend health check fails", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("Network error"));

    render(<App />);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(
        "Unable to reach backend /health endpoint."
      );
    });
  });
});
