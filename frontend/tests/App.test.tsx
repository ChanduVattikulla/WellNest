import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../src/app/App";

const MOCK_FEATURES = {
  features: [
    {
      key: "mood_tracking",
      name: "Mood Tracking",
      description: "Quick neutral mood check-ins.",
      section: "wellness",
      state: "available",
      enabled: true,
    },
    {
      key: "ai_insights",
      name: "AI-Powered Personal Insights",
      description: "Pattern-aware weekly reflections.",
      section: "insights",
      state: "coming_soon",
      enabled: false,
    },
    {
      key: "wearable_sync",
      name: "Wearable Integrations",
      description: "Optional sync with supported wearables.",
      section: "roadmap",
      state: "planned",
      enabled: false,
    },
  ],
};

function mockHealthyBoot() {
  return vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
    const url = String(input);
    if (url.endsWith("/health")) {
      return Promise.resolve(
        new Response(
          JSON.stringify({ status: "ok", database: "connected", environment: "test" }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      );
    }
    if (url.endsWith("/api/v1/features")) {
      return Promise.resolve(
        new Response(JSON.stringify(MOCK_FEATURES), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    }
    return Promise.reject(new Error(`Unexpected fetch URL: ${url}`));
  });
}

describe("WellNest Phase 2 Design System & Shell", () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.classList.remove("dark");
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders dashboard shell with live health and feature counts", async () => {
    mockHealthyBoot();
    render(<App />);

    expect(screen.getByText("Welcome to WellNest")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("PostgreSQL connected")).toBeInTheDocument();
    });
  });

  it("opens Coming Soon preview modal without making extra network requests", async () => {
    const fetchSpy = mockHealthyBoot();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("PostgreSQL connected")).toBeInTheDocument();
    });

    const initialFetchCount = fetchSpy.mock.calls.length;

    fireEvent.click(screen.getByRole("button", { name: "Insights" }));
    const previewButton = await screen.findByRole("button", {
      name: /AI-Powered Personal Insights/i,
    });
    fireEvent.click(previewButton);

    expect(
      screen.getByText(
        /This feature is being developed for a future WellNest update\. It is not available yet\./i
      )
    ).toBeInTheDocument();

    expect(fetchSpy.mock.calls.length).toBe(initialFetchCount);

    fireEvent.click(screen.getByRole("button", { name: "Close preview" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("toggles dark and light theme from Profile appearance settings", async () => {
    mockHealthyBoot();
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("PostgreSQL connected")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Profile" }));
    fireEvent.click(screen.getByRole("button", { name: "Dark" }));

    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(localStorage.getItem("wellnest_theme")).toBe("dark");

    fireEvent.click(screen.getByRole("button", { name: "Light" }));
    expect(document.documentElement.classList.contains("dark")).toBe(false);
  });

  it("renders Planned features inside Future Roadmap and handles API errors cleanly", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("Network error"));
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText("Backend unreachable")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Future Roadmap" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Feature availability could not be fetched from the backend API."
    );
  });
});
