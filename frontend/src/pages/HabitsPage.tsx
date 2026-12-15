import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  Archive,
  Check,
  CheckSquare,
  Flame,
  History,
  Pause,
  Play,
  Plus,
  Trash2,
} from "lucide-react";

import { PageHeader } from "../components/layout/PageHeader";
import { SectionComingSoonBlock } from "../components/shared/SectionComingSoonBlock";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { Dialog } from "../components/ui/Dialog";
import { Input } from "../components/ui/Input";
import { EmptyState, ErrorBanner, LoadingState } from "../components/ui/StateFeedback";
import {
  ApiError,
  archiveHabit,
  createHabit,
  deleteHabit,
  getHabitDetail,
  listHabits,
  pauseHabit,
  resumeHabit,
  upsertHabitLog,
} from "../services/api";
import type {
  Habit,
  HabitDetail,
  HabitDirection,
  HabitStatus,
  ScheduleType,
  TrackingType,
} from "../types/habits";

const WEEKDAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export function HabitsPage() {
  const [habits, setHabits] = useState<Habit[]>([]);
  const [todayLocal, setTodayLocal] = useState("");
  const [filterStatus, setFilterStatus] = useState<HabitStatus | "all">("active");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Create habit dialog
  const [createOpen, setCreateOpen] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [direction, setDirection] = useState<HabitDirection>("build");
  const [trackingType, setTrackingType] = useState<TrackingType>("binary");
  const [targetValue, setTargetValue] = useState("8");
  const [unit, setUnit] = useState("glasses");
  const [routineStepsText, setRoutineStepsText] = useState("Stretch\nHydrate\nPlan top 3 tasks");
  const [scheduleType, setScheduleType] = useState<ScheduleType>("daily");
  const [scheduleDays, setScheduleDays] = useState<number[]>([0, 2, 4]);
  const [weeklyTargetCount, setWeeklyTargetCount] = useState("3");
  const [challengeDays, setChallengeDays] = useState("");

  // Value inputs per habit for quantity/duration/frequency
  const [valueDrafts, setValueDrafts] = useState<Record<string, string>>({});

  // Detail modal & delete confirm
  const [detailHabit, setDetailHabit] = useState<HabitDetail | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<Habit | null>(null);

  const loadHabits = useCallback(async () => {
    try {
      const res = await listHabits(filterStatus === "all" ? undefined : filterStatus);
      setHabits(res.items);
      setTodayLocal(res.today_local);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to load habits.");
    } finally {
      setLoading(false);
    }
  }, [filterStatus]);

  useEffect(() => {
    loadHabits();
  }, [loadHabits]);

  const handleCreateHabit = async (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setError(null);
    setNotice(null);

    const needsNumeric =
      trackingType === "quantity" ||
      trackingType === "duration" ||
      trackingType === "frequency";
    const steps =
      trackingType === "routine"
        ? routineStepsText
            .split("\n")
            .map((s) => s.trim())
            .filter(Boolean)
        : undefined;

    try {
      await createHabit({
        name: name.trim(),
        description: description.trim() || null,
        direction,
        tracking_type: trackingType,
        target_value: needsNumeric ? Number(targetValue) || 1 : null,
        unit: needsNumeric ? unit.trim() || null : null,
        routine_steps: steps,
        schedule_type: scheduleType,
        schedule_days: scheduleType === "custom_weekly" ? scheduleDays : [],
        weekly_target_count:
          scheduleType === "weekly_target" ? Number(weeklyTargetCount) || 3 : null,
        challenge_days: challengeDays.trim() ? Number(challengeDays) : null,
      });
      setCreateOpen(false);
      setName("");
      setDescription("");
      setChallengeDays("");
      setNotice("Custom habit created.");
      await loadHabits();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to create habit.");
    }
  };

  const handleBinaryToggle = async (habit: Habit) => {
    const nextCompleted = !(habit.today_log?.completed ?? false);
    try {
      await upsertHabitLog(habit.id, todayLocal, { completed: nextCompleted });
      await loadHabits();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to log habit.");
    }
  };

  const handleNumericLog = async (habit: Habit) => {
    const raw =
      valueDrafts[habit.id] ?? String(habit.today_log?.value ?? habit.current_schedule.target_value ?? 1);
    const val = Number(raw);
    if (Number.isNaN(val) || val < 0) return;
    try {
      await upsertHabitLog(habit.id, todayLocal, { value: val });
      setNotice(`Saved progress for "${habit.name}".`);
      await loadHabits();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to save habit progress.");
    }
  };

  const handleRoutineStepToggle = async (habit: Habit, stepId: string) => {
    const currentProgress = { ...(habit.today_log?.routine_progress ?? {}) };
    currentProgress[stepId] = !currentProgress[stepId];
    try {
      await upsertHabitLog(habit.id, todayLocal, { routine_progress: currentProgress });
      await loadHabits();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to update routine step.");
    }
  };

  const openDetails = async (habitId: string) => {
    try {
      const detail = await getHabitDetail(habitId);
      setDetailHabit(detail);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to load habit details.");
    }
  };

  const toggleWeekday = (dayIdx: number) => {
    setScheduleDays((prev) =>
      prev.includes(dayIdx) ? prev.filter((d) => d !== dayIdx) : [...prev, dayIdx].sort()
    );
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Habits"
        subtitle="Custom habits with independent schedules, partial progress, challenges, and streaks."
        action={
          <Button onClick={() => setCreateOpen(true)}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            <span>New habit</span>
          </Button>
        }
      />

      {/* Status Filter */}
      <div className="flex flex-wrap gap-2">
        {(["active", "paused", "archived", "all"] as const).map((st) => (
          <Button
            key={st}
            size="sm"
            variant={filterStatus === st ? "primary" : "secondary"}
            onClick={() => setFilterStatus(st)}
          >
            {st.charAt(0).toUpperCase() + st.slice(1)}
          </Button>
        ))}
      </div>

      {notice && (
        <div className="rounded-xl border border-wn-success/30 bg-wn-success/10 px-4 py-2.5 text-sm text-wn-success">
          {notice}
        </div>
      )}
      {error && <ErrorBanner message={error} />}
      {loading && <LoadingState message="Loading your habits..." />}

      {!loading && habits.length === 0 && (
        <EmptyState
          icon={<CheckSquare className="h-5 w-5" aria-hidden="true" />}
          title={`No ${filterStatus === "all" ? "" : filterStatus} habits yet`}
          description="Create a custom habit with your own tracking type, schedule, and optional challenge duration."
          action={
            <Button size="sm" onClick={() => setCreateOpen(true)}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              <span>Create first habit</span>
            </Button>
          }
        />
      )}

      {!loading && habits.length > 0 && (
        <div className="space-y-4">
          {habits.map((h) => {
            const sched = h.current_schedule;
            const isDoneToday = h.today_log?.completed ?? false;
            const streakUnit = sched.schedule_type === "weekly_target" ? "wk" : "d";
            const canLogToday = !h.is_paused_today && h.status !== "archived";

            return (
              <Card key={h.id}>
                <CardHeader>
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <CardTitle>{h.name}</CardTitle>
                      <Badge variant="accent">{sched.tracking_type}</Badge>
                      <Badge>{sched.schedule_type.replace("_", " ")}</Badge>
                      {h.pause_starts_tomorrow && (
                        <Badge variant="warning">Pause starts tomorrow</Badge>
                      )}
                      {h.status === "paused" && !h.pause_starts_tomorrow && (
                        <Badge variant="warning">Paused</Badge>
                      )}
                      {h.status === "archived" && <Badge>Archived</Badge>}
                    </div>
                    {h.description && <CardDescription>{h.description}</CardDescription>}
                  </div>

                  <div className="flex items-center gap-3 text-xs text-wn-muted shrink-0">
                    <span className="inline-flex items-center gap-1 font-medium text-wn-text">
                      <Flame className="h-3.5 w-3.5 text-wn-accent" aria-hidden="true" />
                      {h.current_streak}
                      {streakUnit}
                    </span>
                    <span>Best: {h.longest_streak}{streakUnit}</span>
                    <span>Rate: {Math.round(h.completion_rate)}%</span>
                  </div>
                </CardHeader>

                {/* Weekly Target or Challenge Summary */}
                {h.weekly_progress && (
                  <p className="mb-3 text-xs text-wn-muted">
                    This week: {h.weekly_progress.completed_count} /{" "}
                    {h.weekly_progress.target_count} completions
                    {h.weekly_progress.is_week_complete ? " (Weekly goal reached)" : ""}
                  </p>
                )}
                {h.challenge_summary && (
                  <p className="mb-3 text-xs text-wn-muted">
                    {h.challenge_summary.challenge_days}-day challenge: {h.challenge_summary.completed_days} completed ·{" "}
                    {h.challenge_summary.remaining_scheduled_days} remaining
                  </p>
                )}

                {/* Today Interactive Logger */}
                {canLogToday && (
                  <div className="mb-4 rounded-xl border border-wn-border bg-wn-elevated/35 p-3">
                    {(sched.tracking_type === "binary" ||
                      sched.tracking_type === "avoidance") && (
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs text-wn-muted">
                          {sched.tracking_type === "avoidance"
                            ? "Avoided today?"
                            : "Today's check-in"}
                        </span>
                        <Button
                          size="sm"
                          variant={isDoneToday ? "primary" : "secondary"}
                          onClick={() => handleBinaryToggle(h)}
                        >
                          <Check className="h-3.5 w-3.5" aria-hidden="true" />
                          <span>{isDoneToday ? "Completed today" : "Mark complete"}</span>
                        </Button>
                      </div>
                    )}

                    {(sched.tracking_type === "quantity" ||
                      sched.tracking_type === "duration" ||
                      sched.tracking_type === "frequency") && (
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-xs text-wn-muted">
                          Target: {h.direction === "reduce" ? "<=" : ">="}{" "}
                          {sched.target_value} {sched.unit ?? ""}
                          {h.today_log
                            ? ` (Saved today: ${h.today_log.value ?? 0})`
                            : ""}
                        </span>
                        <div className="flex items-center gap-2">
                          <input
                            type="number"
                            min={0}
                            step="any"
                            value={
                              valueDrafts[h.id] ??
                              String(h.today_log?.value ?? sched.target_value ?? 1)
                            }
                            onChange={(e) =>
                              setValueDrafts((prev) => ({ ...prev, [h.id]: e.target.value }))
                            }
                            className="w-24 rounded-lg border border-wn-border bg-wn-surface px-2.5 py-1 text-xs text-wn-text"
                          />
                          <Button
                            size="sm"
                            variant={isDoneToday ? "primary" : "secondary"}
                            onClick={() => handleNumericLog(h)}
                          >
                            {isDoneToday ? "Target met (Update)" : "Save progress"}
                          </Button>
                        </div>
                      </div>
                    )}

                    {sched.tracking_type === "routine" && sched.routine_steps && (
                      <div className="space-y-1.5">
                        <p className="text-xs text-wn-muted mb-1">Routine checklist:</p>
                        {sched.routine_steps.map((step) => {
                          const checked = Boolean(h.today_log?.routine_progress?.[step.id]);
                          return (
                            <label
                              key={step.id}
                              className="flex items-center gap-2 text-xs text-wn-text cursor-pointer"
                            >
                              <input
                                type="checkbox"
                                checked={checked}
                                onChange={() => handleRoutineStepToggle(h, step.id)}
                                className="rounded border-wn-border accent-wn-accent"
                              />
                              <span className={checked ? "line-through text-wn-muted" : ""}>
                                {step.title}
                              </span>
                            </label>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}

                {/* Actions */}
                <div className="flex flex-wrap items-center gap-2">
                  <Button size="sm" variant="ghost" onClick={() => openDetails(h.id)}>
                    <History className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>History</span>
                  </Button>
                  {h.status === "active" && (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={async () => {
                        await pauseHabit(h.id);
                        await loadHabits();
                      }}
                    >
                      <Pause className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Pause</span>
                    </Button>
                  )}
                  {h.status === "paused" && (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={async () => {
                        await resumeHabit(h.id);
                        await loadHabits();
                      }}
                    >
                      <Play className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Resume</span>
                    </Button>
                  )}
                  {h.status !== "archived" && (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={async () => {
                        await archiveHabit(h.id);
                        await loadHabits();
                      }}
                    >
                      <Archive className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Archive</span>
                    </Button>
                  )}
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => setConfirmDelete(h)}
                    aria-label={`Delete ${h.name}`}
                  >
                    <Trash2 className="h-3.5 w-3.5 text-wn-error" aria-hidden="true" />
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <SectionComingSoonBlock section="habits" />

      {/* Create Habit Modal */}
      <Dialog
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Create Custom Habit"
      >
        <form onSubmit={handleCreateHabit} className="space-y-3 max-h-[75vh] overflow-y-auto pr-1">
          <Input
            label="Habit name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Drink water, Morning walk, Screen-free evening"
            required
          />
          <Input
            label="Description (optional)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Why this matters to you"
          />

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-wn-text mb-1">Direction</label>
              <select
                value={direction}
                onChange={(e) => setDirection(e.target.value as HabitDirection)}
                className="w-full rounded-xl border border-wn-border bg-wn-surface px-3 py-2 text-xs text-wn-text"
              >
                <option value="build">Build habit</option>
                <option value="reduce">Reduce / avoid</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-wn-text mb-1">Tracking type</label>
              <select
                value={trackingType}
                onChange={(e) => setTrackingType(e.target.value as TrackingType)}
                className="w-full rounded-xl border border-wn-border bg-wn-surface px-3 py-2 text-xs text-wn-text"
              >
                <option value="binary">Binary (Done / Not done)</option>
                <option value="quantity">Quantity (e.g. glasses)</option>
                <option value="duration">Duration (e.g. minutes)</option>
                <option value="frequency">Frequency (times/day)</option>
                <option value="avoidance">Avoidance</option>
                <option value="routine">Routine checklist</option>
              </select>
            </div>
          </div>

          {(trackingType === "quantity" ||
            trackingType === "duration" ||
            trackingType === "frequency") && (
            <div className="grid grid-cols-2 gap-3">
              <Input
                label="Daily target"
                type="number"
                min="1"
                value={targetValue}
                onChange={(e) => setTargetValue(e.target.value)}
              />
              <Input
                label="Unit"
                value={unit}
                onChange={(e) => setUnit(e.target.value)}
                placeholder="minutes / glasses / times"
              />
            </div>
          )}

          {trackingType === "routine" && (
            <div>
              <label className="block text-xs font-medium text-wn-text mb-1">
                Routine steps (one per line)
              </label>
              <textarea
                rows={3}
                value={routineStepsText}
                onChange={(e) => setRoutineStepsText(e.target.value)}
                className="w-full rounded-xl border border-wn-border bg-wn-surface px-3 py-2 text-xs text-wn-text"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-wn-text mb-1">Schedule</label>
            <select
              value={scheduleType}
              onChange={(e) => setScheduleType(e.target.value as ScheduleType)}
              className="w-full rounded-xl border border-wn-border bg-wn-surface px-3 py-2 text-xs text-wn-text"
            >
              <option value="daily">Every day</option>
              <option value="weekdays">Weekdays (Mon–Fri)</option>
              <option value="custom_weekly">Selected weekdays</option>
              <option value="weekly_target">Target days per week</option>
            </select>
          </div>

          {scheduleType === "custom_weekly" && (
            <div className="flex flex-wrap gap-1.5">
              {WEEKDAY_LABELS.map((label, idx) => (
                <button
                  key={label}
                  type="button"
                  onClick={() => toggleWeekday(idx)}
                  className={`rounded-lg border px-2.5 py-1 text-xs ${
                    scheduleDays.includes(idx)
                      ? "border-wn-accent bg-wn-accent text-white"
                      : "border-wn-border text-wn-muted"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          )}

          {scheduleType === "weekly_target" && (
            <Input
              label="Target active days per week (1–7)"
              type="number"
              min="1"
              max="7"
              value={weeklyTargetCount}
              onChange={(e) => setWeeklyTargetCount(e.target.value)}
            />
          )}

          <Input
            label="Challenge duration in days (optional)"
            type="number"
            min="1"
            value={challengeDays}
            onChange={(e) => setChallengeDays(e.target.value)}
            placeholder="e.g. 30"
          />

          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Create habit</Button>
          </div>
        </form>
      </Dialog>

      {/* Habit Detail History Modal */}
      <Dialog
        open={Boolean(detailHabit)}
        onClose={() => setDetailHabit(null)}
        title={detailHabit?.name ?? "Habit History"}
      >
        {detailHabit && (
          <div className="space-y-4 text-xs">
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded-xl border border-wn-border p-2">
                <p className="text-wn-muted">Current Streak</p>
                <p className="text-base font-semibold text-wn-text">
                  {detailHabit.current_streak}
                </p>
              </div>
              <div className="rounded-xl border border-wn-border p-2">
                <p className="text-wn-muted">Longest Streak</p>
                <p className="text-base font-semibold text-wn-text">
                  {detailHabit.longest_streak}
                </p>
              </div>
              <div className="rounded-xl border border-wn-border p-2">
                <p className="text-wn-muted">Completion</p>
                <p className="text-base font-semibold text-wn-text">
                  {Math.round(detailHabit.completion_rate)}%
                </p>
              </div>
            </div>

            <div>
              <p className="font-medium text-wn-text mb-1.5">Recent Calendar History</p>
              <div className="grid grid-cols-7 gap-1">
                {detailHabit.calendar_history.slice(-14).map((day) => (
                  <div
                    key={day.date}
                    title={`${day.date}: ${
                      day.paused
                        ? "Paused"
                        : day.completed
                          ? "Completed"
                          : day.partial
                            ? "Partial"
                            : day.scheduled
                              ? "Missed/Pending"
                              : "Unscheduled"
                    }`}
                    className={`rounded-md p-1.5 text-center text-[10px] ${
                      day.completed
                        ? "bg-wn-accent text-white"
                        : day.paused
                          ? "bg-wn-warning/20 text-wn-warning"
                          : day.partial
                            ? "bg-wn-accent/30 text-wn-text"
                            : "bg-wn-elevated text-wn-muted"
                    }`}
                  >
                    {day.date.slice(8)}
                  </div>
                ))}
              </div>
            </div>

            <div className="flex justify-end">
              <Button variant="secondary" size="sm" onClick={() => setDetailHabit(null)}>
                Close
              </Button>
            </div>
          </div>
        )}
      </Dialog>

      {/* Delete Confirmation */}
      <Dialog
        open={Boolean(confirmDelete)}
        onClose={() => setConfirmDelete(null)}
        title="Delete habit?"
      >
        <p className="text-sm text-wn-muted mb-4">
          Permanently delete &ldquo;{confirmDelete?.name}&rdquo; and its logs?
        </p>
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setConfirmDelete(null)}>
            Cancel
          </Button>
          <Button
            variant="danger"
            onClick={async () => {
              if (!confirmDelete) return;
              await deleteHabit(confirmDelete.id);
              setConfirmDelete(null);
              await loadHabits();
            }}
          >
            Delete
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
