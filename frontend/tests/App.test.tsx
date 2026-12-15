import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../src/app/App";

const MOCK_USER = {
  id: "u1",
  email: "demo@wellnest.app",
  display_name: "Demo Explorer",
  timezone: "UTC",
  theme_preference: "light",
  is_active: true,
  created_at: "2026-12-15T00:00:00Z",
};

const MOCK_FEATURES = {
  features: [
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

const MOCK_DASHBOARD = {
  today_local: "2026-12-15",
  timezone: "UTC",
  greeting_name: "Demo Explorer",
  today_moods: [],
  latest_mood: null,
  today_habits: [],
  daily_progress: {
    habits_completed_today: 0,
    habits_total_today: 0,
    completion_percentage: 0,
    moods_logged_today: 0,
    journals_written_today: 0,
    exercises_completed_today: 0,
  },
  latest_journal: null,
  suggested_exercise: null,
  weekly_insight_preview: {
    window_start: "2026-12-09",
    window_end: "2026-12-15",
    mood_entries_count: 0,
    habits_completed_count: 0,
    average_mood: null,
    most_consistent_habit_name: null,
    headline: "Log a mood or habit to begin tracking this week.",
  },
};

function setupFetchMock(authenticated: boolean) {
  return vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
    const url = String(input);
    if (url.endsWith("/health")) {
      return Promise.resolve(
        new Response(JSON.stringify({ status: "ok", database: "connected" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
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
    if (url.endsWith("/api/v1/auth/csrf")) {
      return Promise.resolve(
        new Response(JSON.stringify({ csrf_token: "test-csrf" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    }
    if (url.endsWith("/api/v1/auth/me")) {
      if (!authenticated) {
        return Promise.resolve(
          new Response(JSON.stringify({ detail: "Not authenticated" }), {
            status: 401,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      return Promise.resolve(
        new Response(JSON.stringify(MOCK_USER), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    }
    if (url.endsWith("/api/v1/auth/demo")) {
      return Promise.resolve(
        new Response(JSON.stringify({ user: MOCK_USER }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    }
    if (url.endsWith("/api/v1/dashboard/today")) {
      return Promise.resolve(
        new Response(JSON.stringify(MOCK_DASHBOARD), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        })
      );
    }
    if (url.endsWith("/api/v1/insights/summary")) {
      return Promise.resolve(
        new Response(
          JSON.stringify({
            window_start: "2026-12-09",
            window_end: "2026-12-15",
            mood_entries_count: 0,
            average_mood: null,
            habits_completed_count: 0,
            journal_entries_count: 0,
            exercise_sessions_count: 0,
            active_days_count: 0,
            most_consistent_habit: null,
            observations: [{ key: "empty", category: "summary", text: "No entries yet." }],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        )
      );
    }
    return Promise.resolve(
      new Response(JSON.stringify({ items: [], total: 0 }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      })
    );
  });
}

describe("WellNest V1 Interactive UI", () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.classList.remove("dark");
    window.history.pushState({}, "", "/");
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("redirects unauthenticated visitors to login and allows 1-click Demo sign-in", async () => {
    setupFetchMock(false);
    render(<App />);

    expect(await screen.findByText("Sign in to WellNest")).toBeInTheDocument();
    const demoBtn = screen.getByRole("button", { name: /Continue with Demo Account/i });
    fireEvent.click(demoBtn);

    expect(await screen.findByText(/Welcome back, Demo Explorer/i)).toBeInTheDocument();
  });

  it("opens Coming Soon preview modal in Insights with zero extra network calls", async () => {
    const fetchSpy = setupFetchMock(true);
    render(<App />);

    expect(await screen.findByText(/Welcome back, Demo Explorer/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("link", { name: "Insights" }));
    const previewButton = await screen.findByRole("button", {
      name: /AI-Powered Personal Insights/i,
    });
    const callsBeforeModal = fetchSpy.mock.calls.length;
    fireEvent.click(previewButton);

    expect(
      screen.getByText(
        /This feature is being developed for a future WellNest update\. It is not available yet\./i
      )
    ).toBeInTheDocument();
    expect(fetchSpy.mock.calls.length).toBe(callsBeforeModal);
  });

  it("toggles dark and light theme from Profile settings", async () => {
    setupFetchMock(true);
    render(<App />);

    expect(await screen.findByText(/Welcome back, Demo Explorer/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("link", { name: "Profile" }));

    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Dark" })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: "Dark" }));
    expect(document.documentElement.classList.contains("dark")).toBe(true);
  });
});
