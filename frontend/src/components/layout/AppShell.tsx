import { useState, type ReactNode } from "react";
import {
  BarChart3,
  CheckSquare,
  Compass,
  HeartPulse,
  Home,
  Lightbulb,
  Menu,
  Moon,
  Sun,
  User,
  X,
} from "lucide-react";

import { useTheme } from "../../app/ThemeContext";
import type { HealthStatus } from "../../services/api";
import type { SectionId } from "../../types/features";

interface NavItem {
  id: SectionId;
  label: string;
  icon: typeof Home;
}

const PRIMARY_NAV: NavItem[] = [
  { id: "home", label: "Home", icon: Home },
  { id: "wellness", label: "Wellness", icon: HeartPulse },
  { id: "habits", label: "Habits", icon: CheckSquare },
  { id: "progress", label: "Progress", icon: BarChart3 },
  { id: "insights", label: "Insights", icon: Lightbulb },
  { id: "profile", label: "Profile", icon: User },
];

const MOBILE_PRIMARY_NAV = PRIMARY_NAV.slice(0, 4);

interface AppShellProps {
  activeSection: SectionId;
  onNavigate: (section: SectionId) => void;
  health: HealthStatus | null;
  healthError: string | null;
  children: ReactNode;
}

export function AppShell({
  activeSection,
  onNavigate,
  health,
  healthError,
  children,
}: AppShellProps) {
  const { resolvedTheme, setTheme } = useTheme();
  const [moreOpen, setMoreOpen] = useState(false);

  const toggleQuickTheme = () => {
    setTheme(resolvedTheme === "dark" ? "light" : "dark");
  };

  const handleMobileNav = (section: SectionId) => {
    onNavigate(section);
    setMoreOpen(false);
  };

  const apiHealthy = !healthError && health?.status === "ok";

  return (
    <div className="min-h-screen bg-wn-bg text-wn-text flex flex-col md:flex-row">
      {/* Desktop Sidebar */}
      <aside
        aria-label="Primary navigation"
        className="hidden md:flex md:sticky md:top-0 md:h-screen md:w-64 md:flex-col md:justify-between border-r border-wn-border bg-wn-surface p-5 shrink-0"
      >
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <button
              type="button"
              onClick={() => onNavigate("home")}
              className="flex items-center gap-2.5 text-left"
            >
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-wn-accent text-white font-semibold">
                W
              </span>
              <span>
                <span className="block text-base font-semibold tracking-tight text-wn-text">
                  WellNest
                </span>
                <span className="block text-xs text-wn-muted">Mental Wellness</span>
              </span>
            </button>
          </div>

          <nav className="space-y-1">
            {PRIMARY_NAV.map((item) => {
              const Icon = item.icon;
              const isActive = activeSection === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onNavigate(item.id)}
                  aria-current={isActive ? "page" : undefined}
                  className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-wn-accent text-white"
                      : "text-wn-muted hover:bg-wn-elevated hover:text-wn-text"
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>

          <div className="border-t border-wn-border pt-4 space-y-1">
            <button
              type="button"
              onClick={() => onNavigate("roadmap")}
              aria-current={activeSection === "roadmap" ? "page" : undefined}
              className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2 text-xs font-medium transition-colors ${
                activeSection === "roadmap"
                  ? "bg-wn-elevated text-wn-text"
                  : "text-wn-muted hover:bg-wn-elevated hover:text-wn-text"
              }`}
            >
              <Compass className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>Future Roadmap</span>
            </button>
          </div>
        </div>

        <div className="space-y-3 pt-4 border-t border-wn-border">
          <button
            type="button"
            onClick={toggleQuickTheme}
            className="flex w-full items-center justify-between rounded-xl border border-wn-border bg-wn-elevated/60 px-3.5 py-2 text-xs font-medium text-wn-text hover:bg-wn-elevated"
          >
            <span>{resolvedTheme === "dark" ? "Dark theme" : "Light theme"}</span>
            {resolvedTheme === "dark" ? (
              <Moon className="h-3.5 w-3.5 text-wn-accent" aria-hidden="true" />
            ) : (
              <Sun className="h-3.5 w-3.5 text-wn-accent" aria-hidden="true" />
            )}
          </button>

          <div
            className="flex items-center gap-2 px-1 text-xs text-wn-muted"
            title={health?.detail ?? undefined}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                apiHealthy ? "bg-wn-success" : "bg-wn-warning"
              }`}
              aria-hidden="true"
            />
            <span>
              {healthError
                ? "API offline"
                : apiHealthy
                  ? "API & DB connected"
                  : `API ${health?.status ?? "checking"} (DB pending)`}
            </span>
          </div>
        </div>
      </aside>

      {/* Mobile Top Header */}
      <header className="flex md:hidden items-center justify-between border-b border-wn-border bg-wn-surface px-4 py-3">
        <button
          type="button"
          onClick={() => handleMobileNav("home")}
          className="flex items-center gap-2"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-wn-accent text-sm font-semibold text-white">
            W
          </span>
          <span className="text-base font-semibold tracking-tight text-wn-text">WellNest</span>
        </button>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={toggleQuickTheme}
            aria-label="Toggle theme"
            className="rounded-lg border border-wn-border bg-wn-elevated p-2 text-wn-text"
          >
            {resolvedTheme === "dark" ? (
              <Moon className="h-4 w-4" aria-hidden="true" />
            ) : (
              <Sun className="h-4 w-4" aria-hidden="true" />
            )}
          </button>
          <button
            type="button"
            onClick={() => setMoreOpen((prev) => !prev)}
            aria-label="Open navigation menu"
            aria-expanded={moreOpen}
            className="rounded-lg border border-wn-border bg-wn-elevated p-2 text-wn-text"
          >
            {moreOpen ? (
              <X className="h-4 w-4" aria-hidden="true" />
            ) : (
              <Menu className="h-4 w-4" aria-hidden="true" />
            )}
          </button>
        </div>
      </header>

      {/* Mobile Overflow Drawer */}
      {moreOpen && (
        <div className="md:hidden border-b border-wn-border bg-wn-surface px-4 py-3 space-y-1">
          {[
            { id: "insights" as const, label: "Insights" },
            { id: "profile" as const, label: "Profile & Settings" },
            { id: "roadmap" as const, label: "Future Roadmap" },
            { id: "privacy" as const, label: "Privacy Policy" },
            { id: "about" as const, label: "About WellNest" },
          ].map((entry) => (
            <button
              key={entry.id}
              type="button"
              onClick={() => handleMobileNav(entry.id)}
              className={`block w-full rounded-xl px-3 py-2 text-left text-sm font-medium ${
                activeSection === entry.id
                  ? "bg-wn-accent text-white"
                  : "text-wn-text hover:bg-wn-elevated"
              }`}
            >
              {entry.label}
            </button>
          ))}
        </div>
      )}

      {/* Main Content */}
      <main className="flex-1 min-w-0 pb-20 md:pb-8">
        <div className="mx-auto max-w-5xl px-4 py-6 sm:px-6 lg:px-8">{children}</div>
      </main>

      {/* Mobile Compact Bottom Navigation (SRS §4.1) */}
      <nav
        aria-label="Mobile navigation"
        className="fixed bottom-0 inset-x-0 z-30 flex md:hidden items-center justify-around border-t border-wn-border bg-wn-surface/95 backdrop-blur px-2 py-1.5"
      >
        {MOBILE_PRIMARY_NAV.map((item) => {
          const Icon = item.icon;
          const isActive = activeSection === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => handleMobileNav(item.id)}
              aria-current={isActive ? "page" : undefined}
              className={`flex flex-col items-center gap-0.5 rounded-lg px-3 py-1.5 text-[11px] font-medium ${
                isActive ? "text-wn-accent" : "text-wn-muted"
              }`}
            >
              <Icon className="h-4 w-4" aria-hidden="true" />
              <span>{item.label}</span>
            </button>
          );
        })}
        <button
          type="button"
          onClick={() => setMoreOpen((prev) => !prev)}
          aria-expanded={moreOpen}
          className={`flex flex-col items-center gap-0.5 rounded-lg px-3 py-1.5 text-[11px] font-medium ${
            activeSection === "insights" ||
            activeSection === "profile" ||
            activeSection === "roadmap"
              ? "text-wn-accent"
              : "text-wn-muted"
          }`}
        >
          <User className="h-4 w-4" aria-hidden="true" />
          <span>More</span>
        </button>
      </nav>
    </div>
  );
}
