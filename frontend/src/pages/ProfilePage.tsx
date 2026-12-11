import { Compass, Download, Lock, Monitor, Moon, Sun, Trash2 } from "lucide-react";

import { useTheme, type ThemeMode } from "../app/ThemeContext";
import { PageHeader } from "../components/layout/PageHeader";
import { SectionComingSoonBlock } from "../components/shared/SectionComingSoonBlock";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import type { SectionId } from "../types/features";

const THEME_OPTIONS: { id: ThemeMode; label: string; icon: typeof Sun }[] = [
  { id: "light", label: "Light", icon: Sun },
  { id: "dark", label: "Dark", icon: Moon },
  { id: "system", label: "System", icon: Monitor },
];

export function ProfilePage({ onNavigate }: { onNavigate: (section: SectionId) => void }) {
  const { theme, setTheme } = useTheme();

  return (
    <div className="space-y-6">
      <PageHeader
        title="Profile & Settings"
        subtitle="Theme preferences, privacy controls, data ownership, and product information."
      />

      {/* Functional in Phase 2: Theme Settings */}
      <Card>
        <CardHeader>
          <div>
            <CardTitle>Appearance</CardTitle>
            <CardDescription>
              Choose your preferred theme. Changes apply immediately and are saved locally.
            </CardDescription>
          </div>
          <Badge variant="success">Available</Badge>
        </CardHeader>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Theme selection">
          {THEME_OPTIONS.map((option) => {
            const Icon = option.icon;
            const active = theme === option.id;
            return (
              <Button
                key={option.id}
                variant={active ? "primary" : "secondary"}
                size="sm"
                aria-pressed={active}
                onClick={() => setTheme(option.id)}
              >
                <Icon className="h-4 w-4" aria-hidden="true" />
                <span>{option.label}</span>
              </Button>
            );
          })}
        </div>
      </Card>

      {/* Account & Data Controls (Activating in Phase 3) */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Lock className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Account &amp; Security</CardTitle>
            </div>
            <Badge variant="default">Phase 3</Badge>
          </CardHeader>
          <CardDescription>
            Sign in, timezone settings, and password updates activate when authentication is
            wired in Phase 3.
          </CardDescription>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Download className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Data Export &amp; Deletion</CardTitle>
            </div>
            <Badge variant="default">Phase 3</Badge>
          </CardHeader>
          <CardDescription>
            Download a full JSON archive of your wellness records or permanently delete your
            account with password confirmation.
          </CardDescription>
          <div className="mt-3 flex items-center gap-2 text-xs text-wn-muted">
            <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Permanent cascade deletion requires explicit final confirmation.</span>
          </div>
        </Card>
      </div>

      <SectionComingSoonBlock section="profile" />

      <Card>
        <CardHeader>
          <div>
            <CardTitle>WellNest Documentation &amp; Roadmap</CardTitle>
            <CardDescription>
              Review how your data is handled and explore planned future expansion items.
            </CardDescription>
          </div>
        </CardHeader>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" size="sm" onClick={() => onNavigate("roadmap")}>
            <Compass className="h-4 w-4" aria-hidden="true" />
            <span>Future Roadmap</span>
          </Button>
          <Button variant="secondary" size="sm" onClick={() => onNavigate("privacy")}>
            Privacy Policy
          </Button>
          <Button variant="secondary" size="sm" onClick={() => onNavigate("about")}>
            About WellNest
          </Button>
        </div>
      </Card>
    </div>
  );
}
