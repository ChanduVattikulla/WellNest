import { useEffect, useState } from "react";
import { Lightbulb } from "lucide-react";

import { PageHeader } from "../components/layout/PageHeader";
import { MedicalDisclaimer } from "../components/shared/MedicalDisclaimer";
import { SectionComingSoonBlock } from "../components/shared/SectionComingSoonBlock";
import { Badge } from "../components/ui/Badge";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { EmptyState, ErrorBanner, LoadingState } from "../components/ui/StateFeedback";
import { ApiError, fetchInsightsSummary } from "../services/api";
import type { InsightsSummary } from "../types/progress";

export function InsightsPage() {
  const [summary, setSummary] = useState<InsightsSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchInsightsSummary()
      .then((res) => {
        setSummary(res);
        setError(null);
      })
      .catch((err) => {
        setError(err instanceof ApiError ? err.detail : "Unable to load insights.");
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Insights"
        subtitle="Factual summaries computed strictly from your recorded entries."
      />

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingState message="Analyzing your recent activity..." />}

      {!loading && summary && (
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Lightbulb className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <div>
                <CardTitle>Weekly Activity Summary</CardTitle>
                <CardDescription>
                  {summary.window_start} to {summary.window_end}
                </CardDescription>
              </div>
            </div>
            <Badge variant="success">{summary.active_days_count} active days</Badge>
          </CardHeader>

          <div className="grid gap-3 sm:grid-cols-4 mb-4 text-center text-xs">
            <div className="rounded-xl border border-wn-border bg-wn-elevated/40 p-3">
              <p className="text-wn-muted">Mood Entries</p>
              <p className="mt-1 text-lg font-semibold text-wn-text">
                {summary.mood_entries_count}
              </p>
            </div>
            <div className="rounded-xl border border-wn-border bg-wn-elevated/40 p-3">
              <p className="text-wn-muted">Average Mood</p>
              <p className="mt-1 text-lg font-semibold text-wn-text">
                {summary.average_mood !== null ? `${summary.average_mood}/5` : "—"}
              </p>
            </div>
            <div className="rounded-xl border border-wn-border bg-wn-elevated/40 p-3">
              <p className="text-wn-muted">Habits Completed</p>
              <p className="mt-1 text-lg font-semibold text-wn-text">
                {summary.habits_completed_count}
              </p>
            </div>
            <div className="rounded-xl border border-wn-border bg-wn-elevated/40 p-3">
              <p className="text-wn-muted">Journals &amp; Toolkit</p>
              <p className="mt-1 text-lg font-semibold text-wn-text">
                {summary.journal_entries_count + summary.exercise_sessions_count}
              </p>
            </div>
          </div>

          {summary.observations.length === 0 ? (
            <EmptyState
              title="No observations yet"
              description="Record moods, journal entries, or habits to view weekly summaries."
            />
          ) : (
            <ul className="space-y-2">
              {summary.observations.map((obs) => (
                <li
                  key={obs.key}
                  className="rounded-xl border border-wn-border bg-wn-elevated/35 px-4 py-2.5 text-sm text-wn-text"
                >
                  {obs.text}
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}

      <SectionComingSoonBlock section="insights" heading="AI & Personalization Previews" />
      <MedicalDisclaimer />
    </div>
  );
}
