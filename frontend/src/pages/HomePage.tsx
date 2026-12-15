import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  ArrowRight,
  BookOpen,
  Calendar,
  Check,
  CheckSquare,
  Lightbulb,
  Smile,
  Sparkles,
  TrendingUp,
  Wind,
} from "lucide-react";
import { useNavigate } from "react-router-dom";

import { useAuth } from "../app/AuthContext";
import { PageHeader } from "../components/layout/PageHeader";
import { MedicalDisclaimer } from "../components/shared/MedicalDisclaimer";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { ErrorBanner, LoadingState } from "../components/ui/StateFeedback";
import {
  ApiError,
  createJournal,
  createMood,
  fetchDashboardToday,
  upsertHabitLog,
} from "../services/api";
import type { DashboardHabitItem, DashboardTodayResponse } from "../types/progress";
import { MOOD_SCALE, type MoodLevel } from "../types/wellness";

export function HomePage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [data, setData] = useState<DashboardTodayResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Quick Mood state
  const [selectedMood, setSelectedMood] = useState<MoodLevel>(4);
  const [moodNote, setMoodNote] = useState("");
  const [savingMood, setSavingMood] = useState(false);
  const [moodFeedback, setMoodFeedback] = useState<string | null>(null);

  // Quick Journal state
  const [journalTitle, setJournalTitle] = useState("");
  const [journalContent, setJournalContent] = useState("");
  const [savingJournal, setSavingJournal] = useState(false);
  const [journalFeedback, setJournalFeedback] = useState<string | null>(null);

  // Habit quick toggle state
  const [busyHabitId, setBusyHabitId] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    try {
      const res = await fetchDashboardToday();
      setData(res);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleQuickMood = async (level: MoodLevel) => {
    setSelectedMood(level);
    setSavingMood(true);
    setMoodFeedback(null);
    const meta = MOOD_SCALE.find((m) => m.level === level);
    try {
      await createMood({
        mood_level: level,
        mood_label: meta?.label ?? "Neutral",
        note: moodNote.trim() || null,
      });
      setMoodNote("");
      setMoodFeedback(`Saved mood: ${meta?.label ?? level}`);
      await loadDashboard();
    } catch (err) {
      setMoodFeedback(err instanceof ApiError ? err.detail : "Failed to save mood.");
    } finally {
      setSavingMood(false);
    }
  };

  const handleQuickJournal = async (e: FormEvent) => {
    e.preventDefault();
    if (!journalContent.trim()) return;
    setSavingJournal(true);
    setJournalFeedback(null);
    try {
      await createJournal({
        title: journalTitle.trim() || null,
        content: journalContent.trim(),
      });
      setJournalTitle("");
      setJournalContent("");
      setJournalFeedback("Journal entry saved privately.");
      await loadDashboard();
    } catch (err) {
      setJournalFeedback(
        err instanceof ApiError ? err.detail : "Failed to save journal entry."
      );
    } finally {
      setSavingJournal(false);
    }
  };

  const handleToggleBinaryHabit = async (habit: DashboardHabitItem) => {
    if (!data) return;
    setBusyHabitId(habit.habit_id);
    try {
      const nextCompleted = !(habit.today_log?.completed ?? false);
      await upsertHabitLog(habit.habit_id, data.today_local, {
        completed: nextCompleted,
      });
      await loadDashboard();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to update habit log.");
    } finally {
      setBusyHabitId(null);
    }
  };

  const todayLabel = new Intl.DateTimeFormat(undefined, {
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric",
  }).format(new Date());

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Welcome back, ${data?.greeting_name ?? user?.display_name ?? "Friend"}`}
        subtitle={`${todayLabel} · ${data?.timezone ?? user?.timezone ?? "UTC"}`}
        action={
          <div className="flex items-center gap-2 text-xs text-wn-muted">
            <Calendar className="h-4 w-4 text-wn-accent" aria-hidden="true" />
            <span>Track less. Understand more.</span>
          </div>
        }
      />

      {loading && <LoadingState message="Loading today's wellness dashboard..." />}
      {error && <ErrorBanner message={error} />}

      {!loading && data && (
        <>
          {/* Daily Progress Overview Bar */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2.5">
                <TrendingUp className="h-5 w-5 text-wn-accent" aria-hidden="true" />
                <div>
                  <CardTitle>Today&apos;s Overview</CardTitle>
                  <CardDescription>
                    {data.daily_progress.habits_completed_today} of{" "}
                    {data.daily_progress.habits_total_today} scheduled habits completed today
                  </CardDescription>
                </div>
              </div>
              <Badge variant="accent">
                {Math.round(data.daily_progress.completion_percentage)}% complete
              </Badge>
            </CardHeader>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-wn-elevated">
              <div
                className="h-full rounded-full bg-wn-accent transition-all"
                style={{ width: `${Math.min(100, data.daily_progress.completion_percentage)}%` }}
              />
            </div>
            <div className="mt-4 grid grid-cols-3 gap-3 text-center text-xs">
              <div className="rounded-xl border border-wn-border bg-wn-elevated/40 p-2.5">
                <p className="text-wn-muted">Mood Check-ins</p>
                <p className="mt-0.5 text-base font-semibold text-wn-text">
                  {data.daily_progress.moods_logged_today}
                </p>
              </div>
              <div className="rounded-xl border border-wn-border bg-wn-elevated/40 p-2.5">
                <p className="text-wn-muted">Journal Entries</p>
                <p className="mt-0.5 text-base font-semibold text-wn-text">
                  {data.daily_progress.journals_written_today}
                </p>
              </div>
              <div className="rounded-xl border border-wn-border bg-wn-elevated/40 p-2.5">
                <p className="text-wn-muted">Mindful Sessions</p>
                <p className="mt-0.5 text-base font-semibold text-wn-text">
                  {data.daily_progress.exercises_completed_today}
                </p>
              </div>
            </div>
          </Card>

          <div className="grid gap-5 lg:grid-cols-2">
            {/* Quick Mood Check-in */}
            <Card>
              <CardHeader>
                <div className="flex items-center gap-2">
                  <Smile className="h-5 w-5 text-wn-accent" aria-hidden="true" />
                  <div>
                    <CardTitle>Quick Mood Check-in</CardTitle>
                    <CardDescription>
                      {data.latest_mood
                        ? `Latest today: ${data.latest_mood.mood_label}`
                        : "Tap a mood to log in seconds"}
                    </CardDescription>
                  </div>
                </div>
                <Button variant="ghost" size="sm" onClick={() => navigate("/wellness")}>
                  History
                </Button>
              </CardHeader>

              <input
                type="text"
                value={moodNote}
                onChange={(e) => setMoodNote(e.target.value)}
                placeholder="Optional short note (before tapping a mood)..."
                className="mb-3 w-full rounded-xl border border-wn-border bg-wn-surface px-3 py-2 text-xs text-wn-text placeholder:text-wn-muted/70"
              />

              <div className="grid grid-cols-5 gap-2">
                {MOOD_SCALE.map((m) => (
                  <button
                    key={m.level}
                    type="button"
                    disabled={savingMood}
                    onClick={() => handleQuickMood(m.level)}
                    className={`flex flex-col items-center rounded-xl border p-2.5 text-center transition-colors ${
                      selectedMood === m.level && data.latest_mood?.mood_level === m.level
                        ? "border-wn-accent bg-wn-accent/10 text-wn-accent"
                        : "border-wn-border bg-wn-elevated/40 text-wn-text hover:border-wn-accent/50"
                    }`}
                  >
                    <span className="text-base font-semibold">{m.level}</span>
                    <span className="mt-0.5 text-[11px] leading-tight">{m.label}</span>
                  </button>
                ))}
              </div>
              {moodFeedback && (
                <p className="mt-2.5 text-xs text-wn-success">{moodFeedback}</p>
              )}
            </Card>

            {/* Today's Habit Checklist */}
            <Card>
              <CardHeader>
                <div className="flex items-center gap-2">
                  <CheckSquare className="h-5 w-5 text-wn-accent" aria-hidden="true" />
                  <div>
                    <CardTitle>Today&apos;s Habits</CardTitle>
                    <CardDescription>One-tap check-in for scheduled routines</CardDescription>
                  </div>
                </div>
                <Button variant="ghost" size="sm" onClick={() => navigate("/habits")}>
                  Manage
                </Button>
              </CardHeader>

              {data.today_habits.length === 0 ? (
                <div className="rounded-xl border border-dashed border-wn-border p-5 text-center space-y-2">
                  <p className="text-sm text-wn-muted">No habits scheduled for today yet.</p>
                  <Button size="sm" variant="secondary" onClick={() => navigate("/habits")}>
                    Create a custom habit
                  </Button>
                </div>
              ) : (
                <ul className="space-y-2">
                  {data.today_habits.map((h) => {
                    const isDone = h.today_log?.completed ?? false;
                    const isToggleable =
                      h.tracking_type === "binary" || h.tracking_type === "avoidance";
                    return (
                      <li
                        key={h.habit_id}
                        className="flex items-center justify-between gap-3 rounded-xl border border-wn-border bg-wn-elevated/40 px-3.5 py-2.5"
                      >
                        <div className="min-w-0">
                          <p
                            className={`text-sm font-medium truncate ${
                              isDone ? "line-through text-wn-muted" : "text-wn-text"
                            }`}
                          >
                            {h.name}
                          </p>
                          <div className="flex flex-wrap items-center gap-2 text-xs text-wn-muted">
                            <span>Streak: {h.current_streak}</span>
                            {h.pause_starts_tomorrow && (
                              <Badge variant="warning">Pause starts tomorrow</Badge>
                            )}
                            {h.archive_starts_tomorrow && (
                              <Badge variant="default">Archived tomorrow</Badge>
                            )}
                          </div>
                        </div>

                        {isToggleable ? (
                          <Button
                            size="sm"
                            variant={isDone ? "primary" : "secondary"}
                            disabled={busyHabitId === h.habit_id}
                            onClick={() => handleToggleBinaryHabit(h)}
                          >
                            <Check className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>{isDone ? "Done" : "Mark done"}</span>
                          </Button>
                        ) : (
                          <Button
                            size="sm"
                            variant="secondary"
                            onClick={() => navigate("/habits")}
                          >
                            {isDone ? "Completed" : "Log progress"}
                          </Button>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
            </Card>

            {/* Quick Journal Action */}
            <Card>
              <CardHeader>
                <div className="flex items-center gap-2">
                  <BookOpen className="h-5 w-5 text-wn-accent" aria-hidden="true" />
                  <div>
                    <CardTitle>Quick Journal</CardTitle>
                    <CardDescription>Write a quick private reflection</CardDescription>
                  </div>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => navigate("/wellness?tab=journal")}
                >
                  Open Journal
                </Button>
              </CardHeader>

              <form onSubmit={handleQuickJournal} className="space-y-2.5">
                <input
                  type="text"
                  value={journalTitle}
                  onChange={(e) => setJournalTitle(e.target.value)}
                  placeholder="Optional title..."
                  className="w-full rounded-xl border border-wn-border bg-wn-surface px-3 py-2 text-xs text-wn-text placeholder:text-wn-muted/70"
                />
                <textarea
                  rows={3}
                  value={journalContent}
                  onChange={(e) => setJournalContent(e.target.value)}
                  placeholder="What is on your mind today?"
                  className="w-full rounded-xl border border-wn-border bg-wn-surface px-3 py-2 text-sm text-wn-text placeholder:text-wn-muted/70"
                />
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs text-wn-success">{journalFeedback ?? ""}</span>
                  <Button
                    type="submit"
                    size="sm"
                    disabled={savingJournal || !journalContent.trim()}
                  >
                    {savingJournal ? "Saving..." : "Save entry"}
                  </Button>
                </div>
              </form>

              {data.latest_journal && (
                <div className="mt-3 rounded-xl border border-wn-border bg-wn-elevated/40 p-3 text-xs">
                  <p className="font-medium text-wn-text">
                    Latest ({data.latest_journal.entry_date}):{" "}
                    {data.latest_journal.title || "Untitled entry"}
                  </p>
                  <p className="mt-1 text-wn-muted">{data.latest_journal.excerpt}</p>
                </div>
              )}
            </Card>

            {/* Suggested Exercise & Weekly Insight Preview */}
            <div className="space-y-5">
              <Card>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <Wind className="h-5 w-5 text-wn-accent" aria-hidden="true" />
                    <div>
                      <CardTitle>Suggested Wellness Activity</CardTitle>
                      <CardDescription>
                        {data.suggested_exercise?.title ?? "Mindful breathing exercise"}
                      </CardDescription>
                    </div>
                  </div>
                  <Badge variant="accent">
                    {data.suggested_exercise
                      ? `${Math.round(data.suggested_exercise.duration_seconds / 60)} min`
                      : "Toolkit"}
                  </Badge>
                </CardHeader>
                <p className="text-xs text-wn-muted">
                  {data.suggested_exercise?.description ??
                    "Take a brief pause with a guided breathing or grounding activity."}
                </p>
                <div className="mt-3">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => navigate("/wellness?tab=toolkit")}
                  >
                    <span>Start guided exercise</span>
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Button>
                </div>
              </Card>

              <Card>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <Lightbulb className="h-5 w-5 text-wn-accent" aria-hidden="true" />
                    <div>
                      <CardTitle>Weekly Insight Preview</CardTitle>
                      {data.weekly_insight_preview && (
                        <CardDescription>
                          {data.weekly_insight_preview.window_start} to{" "}
                          {data.weekly_insight_preview.window_end}
                        </CardDescription>
                      )}
                    </div>
                  </div>
                  <Sparkles className="h-4 w-4 text-wn-accent" aria-hidden="true" />
                </CardHeader>
                {data.weekly_insight_preview ? (
                  <>
                    <p className="text-sm text-wn-text">{data.weekly_insight_preview.headline}</p>
                    <div className="mt-3 flex items-center justify-between text-xs text-wn-muted">
                      <span>
                        Moods: {data.weekly_insight_preview.mood_entries_count} · Habits:{" "}
                        {data.weekly_insight_preview.habits_completed_count}
                      </span>
                      <button
                        type="button"
                        onClick={() => navigate("/insights")}
                        className="font-medium text-wn-accent hover:underline"
                      >
                        View Insights
                      </button>
                    </div>
                  </>
                ) : (
                  <p className="text-sm text-wn-muted">
                    Log moods and habits to generate your weekly insight preview.
                  </p>
                )}
              </Card>
            </div>
          </div>
        </>
      )}

      <MedicalDisclaimer />
    </div>
  );
}
