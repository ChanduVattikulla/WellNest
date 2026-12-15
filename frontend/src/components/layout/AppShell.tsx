import { useState, type ReactNode } from "react";
import {
  BarChart3,
  CheckSquare,
  Compass,
  HeartPulse,
  Home,
  Lightbulb,
  LogOut,
  Menu,
  Moon,
  Sun,
  User,
  X,
} from "lucide-react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../../app/AuthContext";
import { useTheme } from "../../app/ThemeContext";
import type { HealthStatus } from "../../services/api";

interface NavItem {
  to: string;
  label: string;
  icon: typeof Home;
}

const PRIMARY_NAV: NavItem[] = [
  { to: "/", label: "Home", icon: Home },
  { to: "/wellness", label: "Wellness", icon: HeartPulse },
  { to: "/habits", label: "Habits", icon: CheckSquare },
  { to: "/progress", label: "Progress", icon: BarChart3 },
  { to: "/insights", label: "Insights", icon: Lightbulb },
  { to: "/profile", label: "Profile", icon: User },
];

const MOBILE_PRIMARY_NAV = PRIMARY_NAV.slice(0, 4);

interface AppShellProps {
  health: HealthStatus | null;
  healthError: string | null;
  children: ReactNode;
}

export function AppShell({ health, healthError, children }: AppShellProps) {
  const { resolvedTheme, setTheme } = useTheme();
  const { user, logoutUser } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [moreOpen, setMoreOpen] = useState(false);

  const toggleQuickTheme = () => {
    setTheme(resolvedTheme === "dark" ? "light" : "dark");
  };

  const handleLogout = async () => {
    setMoreOpen(false);
    await logoutUser();
    navigate("/login", { replace: true });
  };

  const apiHealthy = !healthError && health?.status === "ok";
  const moreActive = ["/insights", "/profile", "/roadmap", "/privacy", "/about"].includes(
    location.pathname
  );

  return (
    <div className="min-h-screen bg-wn-bg text-wn-text flex flex-col md:flex-row">
      {/* Desktop Sidebar */}
      <aside
        aria-label="Primary navigation"
        className="hidden md:flex md:sticky md:top-0 md:h-screen md:w-64 md:flex-col md:justify-between border-r border-wn-border bg-wn-surface p-5 shrink-0"
      >
        <div className="space-y-6">
          <NavLink to="/" className="flex items-center gap-2.5 text-left">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-wn-accent">
              <img src="/guru-white.png" alt="" className="h-5 w-5" aria-hidden="true" />
            </span>
            <span>
              <span className="block text-base font-semibold tracking-tight text-wn-text">
                WellNest
              </span>
              <span className="block text-xs text-wn-muted">
                {user ? user.display_name : "Mental Wellness"}
              </span>
            </span>
          </NavLink>

          <nav className="space-y-1">
            {PRIMARY_NAV.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/"}
                  className={({ isActive }) =>
                    `flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors ${
                      isActive
                        ? "bg-wn-accent text-white"
                        : "text-wn-muted hover:bg-wn-elevated hover:text-wn-text"
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{item.label}</span>
                </NavLink>
              );
            })}
          </nav>

          <div className="border-t border-wn-border pt-4 space-y-1">
            <NavLink
              to="/roadmap"
              className={({ isActive }) =>
                `flex w-full items-center gap-3 rounded-xl px-3.5 py-2 text-xs font-medium transition-colors ${
                  isActive
                    ? "bg-wn-elevated text-wn-text"
                    : "text-wn-muted hover:bg-wn-elevated hover:text-wn-text"
                }`
              }
            >
              <Compass className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>Future Roadmap</span>
            </NavLink>
          </div>
        </div>

        <div className="space-y-2.5 pt-4 border-t border-wn-border">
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

          {user && (
            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full items-center justify-between rounded-xl border border-wn-border px-3.5 py-2 text-xs font-medium text-wn-muted hover:bg-wn-elevated hover:text-wn-text"
            >
              <span>Sign out</span>
              <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          )}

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
                  : `API ${health?.status ?? "checking"}`}
            </span>
          </div>
        </div>
      </aside>

      {/* Mobile Top Header */}
      <header className="flex md:hidden items-center justify-between border-b border-wn-border bg-wn-surface px-4 py-3">
        <NavLink to="/" onClick={() => setMoreOpen(false)} className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-wn-accent">
            <img src="/guru-white.png" alt="" className="h-4 w-4" aria-hidden="true" />
          </span>
          <span className="text-base font-semibold tracking-tight text-wn-text">WellNest</span>
        </NavLink>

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
            { to: "/insights", label: "Insights" },
            { to: "/profile", label: "Profile & Settings" },
            { to: "/roadmap", label: "Future Roadmap" },
            { to: "/privacy", label: "Privacy Policy" },
            { to: "/about", label: "About WellNest" },
          ].map((entry) => (
            <NavLink
              key={entry.to}
              to={entry.to}
              onClick={() => setMoreOpen(false)}
              className={({ isActive }) =>
                `block w-full rounded-xl px-3 py-2 text-left text-sm font-medium ${
                  isActive ? "bg-wn-accent text-white" : "text-wn-text hover:bg-wn-elevated"
                }`
              }
            >
              {entry.label}
            </NavLink>
          ))}
          {user && (
            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-left text-sm font-medium text-wn-error hover:bg-wn-elevated"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              <span>Sign out</span>
            </button>
          )}
        </div>
      )}

      {/* Main Content */}
      <main className="flex-1 min-w-0 pb-20 md:pb-8">
        <div className="mx-auto max-w-5xl px-4 py-6 sm:px-6 lg:px-8">{children}</div>
      </main>

      {/* Mobile Compact Bottom Navigation */}
      <nav
        aria-label="Mobile navigation"
        className="fixed bottom-0 inset-x-0 z-30 flex md:hidden items-center justify-around border-t border-wn-border bg-wn-surface/95 backdrop-blur px-2 py-1.5"
      >
        {MOBILE_PRIMARY_NAV.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              onClick={() => setMoreOpen(false)}
              className={({ isActive }) =>
                `flex flex-col items-center gap-0.5 rounded-lg px-3 py-1.5 text-[11px] font-medium ${
                  isActive ? "text-wn-accent" : "text-wn-muted"
                }`
              }
            >
              <Icon className="h-4 w-4" aria-hidden="true" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
        <button
          type="button"
          onClick={() => setMoreOpen((prev) => !prev)}
          aria-expanded={moreOpen}
          className={`flex flex-col items-center gap-0.5 rounded-lg px-3 py-1.5 text-[11px] font-medium ${
            moreActive ? "text-wn-accent" : "text-wn-muted"
          }`}
        >
          <User className="h-4 w-4" aria-hidden="true" />
          <span>More</span>
        </button>
      </nav>
    </div>
  );
}
