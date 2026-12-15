import { useCallback, useEffect, useState } from "react";
import { Award, BarChart3, Flame } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { PageHeader } from "../components/layout/PageHeader";
import { SectionComingSoonBlock } from "../components/shared/SectionComingSoonBlock";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { EmptyState, ErrorBanner, LoadingState } from "../components/ui/StateFeedback";
import {
  ApiError,
  fetchAchievements,
  fetchHeatmap,
  fetchMoodTimeline,
  fetchProgressHabits,
  fetchProgressSummary,
} from "../services/api";
import type {
  AchievementsResponse,
  HabitProgressResponse,
  HeatmapResponse,
  MoodTimelineResponse,
  ProgressRange,
  ProgressSummary,
} from "../types/progress";

const INTENSITY_CLASSES: Record<number, string> = {
  0: "bg-wn-elevated",
  1: "bg-wn-accent/25",
  2: "bg-wn-accent/50",
  3: "bg-wn-accent/75",
  4: "bg-wn-accent",
};

export function ProgressPage() {
  const [range, setRange] = useState<ProgressRange>("week");
  const [summary, setSummary] = useState<ProgressSummary | null>(null);
  const [timeline, setTimeline] = useState<MoodTimelineResponse | null>(null);
  const [heatmap, setHeatmap] = useState<HeatmapResponse | null>(null);
  const [habitsProgress, setHabitsProgress] = useState<HabitProgressResponse | null>(null);
  const [achievements, setAchievements] = useState<AchievementsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadProgress = useCallback(async () => {
    setLoading(true);
    try {
      const [sumRes, timeRes, heatRes, habRes, achRes] = await Promise.all([
        fetchProgressSummary(range),
        fetchMoodTimeline(range === "week" ? 7 : 30),
        fetchHeatmap(90),
        fetchProgressHabits(),
        fetchAchievements(),
      ]);
      setSummary(sumRes);
      setTimeline(timeRes);
      setHeatmap(heatRes);
      setHabitsProgress(habRes);
      setAchievements(achRes);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to load progress metrics.");
    } finally {
      setLoading(false);
    }
  }, [range]);

  useEffect(() => {
    loadProgress();
  }, [loadProgress]);

  const timelinePoints =
    timeline?.points.filter((pt) => pt.average_mood !== null) ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Progress"
        subtitle="Real-data summaries, mood charts, activity heatmap, streaks, and milestones."
        action={
          <div className="flex gap-2">
            {(["week", "month"] as const).map((r) => (
              <Button
                key={r}
                size="sm"
                variant={range === r ? "primary" : "secondary"}
                onClick={() => setRange(r)}
              >
                {r === "week" ? "This Week" : "This Month"}
              </Button>
            ))}
          </div>
        }
      />

      {error && <ErrorBanner message={error} />}
      {loading && <LoadingState message="Calculating progress from stored records..." />}

      {!loading && summary && (
        <>
          {/* Summary Stats */}
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Card>
              <p className="text-xs text-wn-muted">Active Days</p>
              <p className="mt-1 text-2xl font-semibold text-wn-text">
                {summary.active_days}
              </p>
              <p className="text-xs text-wn-muted mt-0.5">
                {summary.window_start} to {summary.window_end}
              </p>
            </Card>
            <Card>
              <p className="text-xs text-wn-muted">Mood Check-ins</p>
              <p className="mt-1 text-2xl font-semibold text-wn-text">
                {summary.mood_count}
              </p>
              <p className="text-xs text-wn-muted mt-0.5">
                {summary.average_mood !== null
                  ? `Average: ${summary.average_mood}/5`
                  : "No moods logged yet"}
              </p>
            </Card>
            <Card>
              <p className="text-xs text-wn-muted">Habit Completion</p>
              <p className="mt-1 text-2xl font-semibold text-wn-text">
                {summary.habit_completion_rate !== null
                  ? `${Math.round(summary.habit_completion_rate)}%`
                  : "—"}
              </p>
              <p className="text-xs text-wn-muted mt-0.5">
                {summary.habit_completions} / {summary.habit_scheduled_days} scheduled
              </p>
            </Card>
            <Card>
              <p className="text-xs text-wn-muted">Longest Streak Overall</p>
              <p className="mt-1 text-2xl font-semibold text-wn-text">
                {summary.longest_streak_overall}
              </p>
              <p className="text-xs text-wn-muted mt-0.5">
                Journals: {summary.journal_count} · Mindful: {summary.exercise_sessions}
              </p>
            </Card>
          </div>

          {/* Mood Charts */}
          <div className="grid gap-5 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <div>
                  <CardTitle>Mood Timeline</CardTitle>
                  <CardDescription>Daily average mood score (1–5)</CardDescription>
                </div>
                <BarChart3 className="h-4 w-4 text-wn-accent" aria-hidden="true" />
              </CardHeader>
              {timelinePoints.length === 0 ? (
                <EmptyState
                  title="No mood entries in this range"
                  description="Record mood check-ins in Wellness or on Home to see your timeline."
                />
              ) : (
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={timelinePoints}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--wn-border)" />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis domain={[1, 5]} ticks={[1, 2, 3, 4, 5]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Line
                        type="monotone"
                        dataKey="average_mood"
                        stroke="#6C63FF"
                        strokeWidth={2}
                        dot={{ r: 4 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Card>

            <Card>
              <CardHeader>
                <div>
                  <CardTitle>Mood Distribution</CardTitle>
                  <CardDescription>Count of entries by level</CardDescription>
                </div>
              </CardHeader>
              {summary.mood_count === 0 ? (
                <EmptyState
                  title="No distribution yet"
                  description="Mood counts appear automatically once you log entries."
                />
              ) : (
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={summary.mood_distribution}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--wn-border)" />
                      <XAxis dataKey="mood_label" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#6C63FF" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Card>
          </div>

          {/* 90-Day Activity Heatmap */}
          {heatmap && (
            <Card>
              <CardHeader>
                <div>
                  <CardTitle>Activity Heatmap (Last 90 Days)</CardTitle>
                  <CardDescription>
                    {heatmap.active_days} active days · {heatmap.total_activities} total recorded
                    actions
                  </CardDescription>
                </div>
              </CardHeader>
              <div className="flex flex-wrap gap-1.5">
                {heatmap.items.map((day) => (
                  <div
                    key={day.date}
                    title={`${day.date}: ${day.total_count} activities`}
                    className={`h-4 w-4 rounded-sm ${INTENSITY_CLASSES[day.intensity] ?? INTENSITY_CLASSES[0]}`}
                  />
                ))}
              </div>
            </Card>
          )}

          {/* Habit Streaks & Completion Rates */}
          {habitsProgress && (
            <Card>
              <CardHeader>
                <div>
                  <CardTitle>Habit Consistency &amp; Streaks</CardTitle>
                  <CardDescription>
                    Schedule-aware completion rates preserving historical logs
                  </CardDescription>
                </div>
                <Badge variant="accent">
                  {habitsProgress.active_habits_count} active
                </Badge>
              </CardHeader>
              {habitsProgress.items.length === 0 ? (
                <EmptyState
                  title="No habits tracked yet"
                  description="Create habits in the Habits tab to monitor streaks and completion rates."
                />
              ) : (
                <ul className="space-y-3">
                  {habitsProgress.items.map((item) => (
                    <li
                      key={item.habit_id}
                      className="rounded-xl border border-wn-border bg-wn-elevated/35 p-3.5 space-y-1.5"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-semibold text-wn-text">
                            {item.name}
                          </span>
                          <Badge>{item.status}</Badge>
                        </div>
                        <div className="flex items-center gap-3 text-xs text-wn-muted">
                          <span className="inline-flex items-center gap-1 text-wn-text font-medium">
                            <Flame className="h-3.5 w-3.5 text-wn-accent" aria-hidden="true" />
                            {item.current_streak}
                          </span>
                          <span>Best: {item.longest_streak}</span>
                          <span>{Math.round(item.completion_rate)}%</span>
                        </div>
                      </div>
                      <div className="h-1.5 w-full rounded-full bg-wn-elevated overflow-hidden">
                        <div
                          className="h-full bg-wn-accent rounded-full"
                          style={{ width: `${Math.min(100, item.completion_rate)}%` }}
                        />
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          )}

          {/* V1 Participation Milestones */}
          {achievements && (
            <Card>
              <CardHeader>
                <div className="flex items-center gap-2">
                  <Award className="h-5 w-5 text-wn-accent" aria-hidden="true" />
                  <div>
                    <CardTitle>Milestones &amp; Achievements</CardTitle>
                    <CardDescription>
                      {achievements.unlocked_count} of {achievements.total_count} unlocked
                    </CardDescription>
                  </div>
                </div>
              </CardHeader>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {achievements.items.map((ach) => (
                  <div
                    key={ach.code}
                    className={`rounded-xl border p-3.5 ${
                      ach.unlocked
                        ? "border-wn-accent/40 bg-wn-accent/10"
                        : "border-wn-border bg-wn-elevated/30 opacity-80"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <span className="text-sm font-semibold text-wn-text">
                        {ach.title}
                      </span>
                      <Badge variant={ach.unlocked ? "success" : "default"}>
                        {ach.unlocked ? "Unlocked" : `${ach.current_value}/${ach.threshold}`}
                      </Badge>
                    </div>
                    <p className="text-xs text-wn-muted">{ach.description}</p>
                  </div>
                ))}
              </div>
            </Card>
          )}
        </>
      )}

      <SectionComingSoonBlock section="progress" />
    </div>
  );
}
