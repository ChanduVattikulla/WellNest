import {
  BookOpen,
  Calendar,
  CheckSquare,
  Lightbulb,
  Smile,
  TrendingUp,
  Wind,
} from "lucide-react";

import { useFeatureConfig } from "../app/FeatureConfigContext";
import { PageHeader } from "../components/layout/PageHeader";
import { MedicalDisclaimer } from "../components/shared/MedicalDisclaimer";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import type { HealthStatus } from "../services/api";
import type { SectionId } from "../types/features";

export function HomePage({
  onNavigate,
  health,
  healthError,
}: {
  onNavigate: (section: SectionId) => void;
  health: HealthStatus | null;
  healthError: string | null;
}) {
  const { features } = useFeatureConfig();
  const todayLabel = new Intl.DateTimeFormat(undefined, {
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric",
  }).format(new Date());

  const availableCount = features.filter((f) => f.state === "available").length;
  const comingSoonCount = features.filter((f) => f.state === "coming_soon").length;
  const plannedCount = features.filter((f) => f.state === "planned").length;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Welcome to WellNest"
        subtitle={todayLabel}
        action={
          <div className="flex items-center gap-2 text-xs text-wn-muted">
            <Calendar className="h-4 w-4 text-wn-accent" aria-hidden="true" />
            <span>Track less. Understand more.</span>
          </div>
        }
      />

      {/* Primary Quick Actions Grid (SRS §4.2 Dashboard layout) */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2.5">
              <Smile className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Quick Mood Check-in</CardTitle>
            </div>
            <Badge variant="accent">Phase 4</Badge>
          </CardHeader>
          <CardDescription>
            Fast 5-point neutral mood logging with optional feeling tags and notes.
          </CardDescription>
          <div className="mt-4">
            <Button variant="secondary" size="sm" onClick={() => onNavigate("wellness")}>
              Open Wellness
            </Button>
          </div>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2.5">
              <CheckSquare className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Today&apos;s Habits</CardTitle>
            </div>
            <Badge variant="accent">Phase 5</Badge>
          </CardHeader>
          <CardDescription>
            Schedule-aware daily checklist supporting 6 tracking types and non-judgmental
            streaks.
          </CardDescription>
          <div className="mt-4">
            <Button variant="secondary" size="sm" onClick={() => onNavigate("habits")}>
              Open Habits
            </Button>
          </div>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2.5">
              <BookOpen className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Quick Journal</CardTitle>
            </div>
            <Badge variant="accent">Phase 4</Badge>
          </CardHeader>
          <CardDescription>
            Distraction-free private entries with tags, search, and strict privacy isolation.
          </CardDescription>
          <div className="mt-4">
            <Button variant="secondary" size="sm" onClick={() => onNavigate("wellness")}>
              Open Journal
            </Button>
          </div>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2.5">
              <TrendingUp className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Daily Progress</CardTitle>
            </div>
            <Badge variant="accent">Phase 6</Badge>
          </CardHeader>
          <CardDescription>
            Visual summaries, mood timelines, and heatmaps generated strictly from real stored
            entries.
          </CardDescription>
          <div className="mt-4">
            <Button variant="secondary" size="sm" onClick={() => onNavigate("progress")}>
              View Progress
            </Button>
          </div>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2.5">
              <Wind className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Suggested Wellness Activity</CardTitle>
            </div>
            <Badge variant="accent">Phase 7</Badge>
          </CardHeader>
          <CardDescription>
            Guided breathing, grounding, and short relaxation exercises with accessible pacing.
          </CardDescription>
          <div className="mt-4">
            <Button variant="secondary" size="sm" onClick={() => onNavigate("wellness")}>
              Explore Toolkit
            </Button>
          </div>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2.5">
              <Lightbulb className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Weekly Insight Preview</CardTitle>
            </div>
            <Badge variant="accent">Phase 8</Badge>
          </CardHeader>
          <CardDescription>
            Rule-based observations from real data plus previews of future AI reflections.
          </CardDescription>
          <div className="mt-4">
            <Button variant="secondary" size="sm" onClick={() => onNavigate("insights")}>
              Open Insights
            </Button>
          </div>
        </Card>
      </div>

      {/* Live Infrastructure & Feature Registry Summary (real backend state) */}
      <Card>
        <CardHeader>
          <div>
            <CardTitle>System &amp; Feature Readiness</CardTitle>
            <CardDescription>
              Live status reported by the FastAPI backend and centralized feature registry.
            </CardDescription>
          </div>
          <Badge variant={!healthError && health?.status === "ok" ? "success" : "warning"}>
            {healthError
              ? "Backend unreachable"
              : health?.status === "ok"
                ? "PostgreSQL connected"
                : "Database pending setup"}
          </Badge>
        </CardHeader>
        <div className="grid gap-3 sm:grid-cols-3 text-sm">
          <div className="rounded-xl border border-wn-border bg-wn-elevated/40 p-3">
            <p className="text-xs text-wn-muted">Version 1 Modules</p>
            <p className="mt-1 text-lg font-semibold text-wn-text">{availableCount}</p>
          </div>
          <div className="rounded-xl border border-wn-border bg-wn-elevated/40 p-3">
            <p className="text-xs text-wn-muted">Coming Soon Previews</p>
            <p className="mt-1 text-lg font-semibold text-wn-text">{comingSoonCount}</p>
          </div>
          <div className="rounded-xl border border-wn-border bg-wn-elevated/40 p-3">
            <p className="text-xs text-wn-muted">Planned Expansion</p>
            <p className="mt-1 text-lg font-semibold text-wn-text">{plannedCount}</p>
          </div>
        </div>
        {health?.detail && (
          <p className="mt-3 text-xs text-wn-muted">Backend note: {health.detail}</p>
        )}
      </Card>

      <MedicalDisclaimer />
    </div>
  );
}
