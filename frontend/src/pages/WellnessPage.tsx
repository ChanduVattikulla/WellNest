import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  BookOpen,
  CheckCircle2,
  Edit3,
  Pause,
  Play,
  RotateCcw,
  Search,
  Smile,
  Trash2,
  Wind,
} from "lucide-react";
import { useSearchParams } from "react-router-dom";

import { PageHeader } from "../components/layout/PageHeader";
import { MedicalDisclaimer } from "../components/shared/MedicalDisclaimer";
import { SectionComingSoonBlock } from "../components/shared/SectionComingSoonBlock";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { Dialog } from "../components/ui/Dialog";
import { EmptyState, ErrorBanner, LoadingState } from "../components/ui/StateFeedback";
import {
  ApiError,
  createJournal,
  createMood,
  deleteJournal,
  deleteMood,
  listExerciseLogs,
  listExercises,
  listJournals,
  listMoods,
  logExerciseCompletion,
  updateJournal,
  updateMood,
} from "../services/api";
import {
  MOOD_SCALE,
  MOOD_TAGS,
  type Exercise,
  type ExerciseLog,
  type JournalEntry,
  type MoodEntry,
  type MoodLevel,
} from "../types/wellness";

type WellnessTab = "mood" | "journal" | "toolkit";

export function WellnessPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTab = (searchParams.get("tab") as WellnessTab) || "mood";
  const [activeTab, setActiveTab] = useState<WellnessTab>(
    initialTab === "journal" || initialTab === "toolkit" ? initialTab : "mood"
  );

  // Mood state
  const [moods, setMoods] = useState<MoodEntry[]>([]);
  const [moodLevel, setMoodLevel] = useState<MoodLevel>(4);
  const [moodTags, setMoodTags] = useState<string[]>([]);
  const [moodNote, setMoodNote] = useState("");
  const [editingMood, setEditingMood] = useState<MoodEntry | null>(null);

  // Journal state
  const [journals, setJournals] = useState<JournalEntry[]>([]);
  const [journalQuery, setJournalQuery] = useState("");
  const [journalTitle, setJournalTitle] = useState("");
  const [journalContent, setJournalContent] = useState("");
  const [journalTagsInput, setJournalTagsInput] = useState("");
  const [editingJournal, setEditingJournal] = useState<JournalEntry | null>(null);

  // Toolkit state
  const [exercises, setExercises] = useState<Exercise[]>([]);
  const [exerciseLogs, setExerciseLogs] = useState<ExerciseLog[]>([]);
  const [activeExercise, setActiveExercise] = useState<Exercise | null>(null);
  const [secondsRemaining, setSecondsRemaining] = useState(0);
  const [timerRunning, setTimerRunning] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [confirmDeleteMood, setConfirmDeleteMood] = useState<MoodEntry | null>(null);
  const [confirmDeleteJournal, setConfirmDeleteJournal] = useState<JournalEntry | null>(null);

  const switchTab = (tab: WellnessTab) => {
    setActiveTab(tab);
    setSearchParams({ tab });
    setStatusMessage(null);
  };

  const loadAll = useCallback(async () => {
    try {
      const [mRes, jRes, exRes, exLogRes] = await Promise.all([
        listMoods({ limit: 50 }),
        listJournals({ q: journalQuery.trim() || undefined, limit: 50 }),
        listExercises(),
        listExerciseLogs(),
      ]);
      setMoods(mRes.items);
      setJournals(jRes.items);
      setExercises(exRes.items);
      setExerciseLogs(exLogRes.items);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to load wellness data.");
    } finally {
      setLoading(false);
    }
  }, [journalQuery]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  // Exercise timer tick
  useEffect(() => {
    if (!timerRunning || secondsRemaining <= 0) {
      if (secondsRemaining === 0 && timerRunning) {
        setTimerRunning(false);
      }
      return;
    }
    const id = window.setInterval(() => {
      setSecondsRemaining((prev) => Math.max(0, prev - 1));
    }, 1000);
    return () => window.clearInterval(id);
  }, [timerRunning, secondsRemaining]);

  const toggleMoodTag = (tag: string) => {
    setMoodTags((prev) =>
      prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag]
    );
  };

  const handleSaveMood = async (e: FormEvent) => {
    e.preventDefault();
    setStatusMessage(null);
    const meta = MOOD_SCALE.find((m) => m.level === moodLevel);
    try {
      if (editingMood) {
        await updateMood(editingMood.id, {
          mood_level: moodLevel,
          mood_label: meta?.label ?? "Neutral",
          tags: moodTags,
          note: moodNote.trim() || null,
        });
        setEditingMood(null);
        setStatusMessage("Mood entry updated.");
      } else {
        await createMood({
          mood_level: moodLevel,
          mood_label: meta?.label ?? "Neutral",
          tags: moodTags,
          note: moodNote.trim() || null,
        });
        setStatusMessage("Mood recorded.");
      }
      setMoodTags([]);
      setMoodNote("");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to save mood.");
    }
  };

  const startEditMood = (entry: MoodEntry) => {
    setEditingMood(entry);
    setMoodLevel(entry.mood_level);
    setMoodTags(entry.tags);
    setMoodNote(entry.note ?? "");
    switchTab("mood");
  };

  const handleSaveJournal = async (e: FormEvent) => {
    e.preventDefault();
    if (!journalContent.trim()) return;
    setStatusMessage(null);
    const tags = journalTagsInput
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    try {
      if (editingJournal) {
        await updateJournal(editingJournal.id, {
          title: journalTitle.trim() || null,
          content: journalContent.trim(),
          tags,
        });
        setEditingJournal(null);
        setStatusMessage("Journal entry updated.");
      } else {
        await createJournal({
          title: journalTitle.trim() || null,
          content: journalContent.trim(),
          tags,
        });
        setStatusMessage("Journal entry saved privately.");
      }
      setJournalTitle("");
      setJournalContent("");
      setJournalTagsInput("");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to save journal entry.");
    }
  };

  const startEditJournal = (entry: JournalEntry) => {
    setEditingJournal(entry);
    setJournalTitle(entry.title ?? "");
    setJournalContent(entry.content);
    setJournalTagsInput(entry.tags.join(", "));
    switchTab("journal");
  };

  const openExercisePlayer = (exercise: Exercise) => {
    setActiveExercise(exercise);
    setSecondsRemaining(exercise.duration_seconds);
    setTimerRunning(false);
    setStatusMessage(null);
  };

  const handleCompleteExercise = async () => {
    if (!activeExercise) return;
    setTimerRunning(false);
    const elapsed = Math.max(
      1,
      activeExercise.duration_seconds - secondsRemaining || activeExercise.duration_seconds
    );
    try {
      await logExerciseCompletion(activeExercise.id, elapsed);
      setStatusMessage(`Logged "${activeExercise.title}" completion.`);
      setActiveExercise(null);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to log exercise session.");
    }
  };

  const formatDuration = (totalSeconds: number) => {
    const m = Math.floor(totalSeconds / 60);
    const s = totalSeconds % 60;
    return `${m}:${String(s).padStart(2, "0")}`;
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Wellness"
        subtitle="Mood check-ins, private journaling, and guided breathing exercises."
      />

      {/* Section Tabs */}
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Wellness tools">
        {[
          { id: "mood" as const, label: "Mood Tracker", icon: Smile },
          { id: "journal" as const, label: "Private Journal", icon: BookOpen },
          { id: "toolkit" as const, label: "Breathing & Toolkit", icon: Wind },
        ].map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <Button
              key={tab.id}
              role="tab"
              aria-selected={active}
              variant={active ? "primary" : "secondary"}
              size="sm"
              onClick={() => switchTab(tab.id)}
            >
              <Icon className="h-4 w-4" aria-hidden="true" />
              <span>{tab.label}</span>
            </Button>
          );
        })}
      </div>

      {statusMessage && (
        <div className="flex items-center gap-2 rounded-xl border border-wn-success/30 bg-wn-success/10 px-4 py-2.5 text-sm text-wn-success">
          <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{statusMessage}</span>
        </div>
      )}
      {error && <ErrorBanner message={error} />}
      {loading && <LoadingState message="Loading wellness workspace..." />}

      {/* TAB 1: MOOD TRACKER */}
      {!loading && activeTab === "mood" && (
        <div className="space-y-5">
          <Card>
            <CardHeader>
              <div>
                <CardTitle>
                  {editingMood ? "Edit Mood Entry" : "How are you feeling right now?"}
                </CardTitle>
                <CardDescription>
                  Neutral 5-point check-in — never a clinical diagnosis.
                </CardDescription>
              </div>
              {editingMood && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    setEditingMood(null);
                    setMoodTags([]);
                    setMoodNote("");
                  }}
                >
                  Cancel edit
                </Button>
              )}
            </CardHeader>

            <form onSubmit={handleSaveMood} className="space-y-4">
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
                {MOOD_SCALE.map((m) => (
                  <button
                    key={m.level}
                    type="button"
                    onClick={() => setMoodLevel(m.level)}
                    className={`rounded-xl border p-3 text-left transition-colors ${
                      moodLevel === m.level
                        ? "border-wn-accent bg-wn-accent/10"
                        : "border-wn-border bg-wn-elevated/40 hover:border-wn-accent/40"
                    }`}
                  >
                    <p className="text-sm font-semibold text-wn-text">
                      {m.level} · {m.label}
                    </p>
                    <p className="text-[11px] text-wn-muted">{m.shortDesc}</p>
                  </button>
                ))}
              </div>

              <div>
                <p className="mb-2 text-xs font-medium text-wn-muted">
                  Optional feeling tags
                </p>
                <div className="flex flex-wrap gap-2">
                  {MOOD_TAGS.map((tag) => {
                    const selected = moodTags.includes(tag);
                    return (
                      <button
                        key={tag}
                        type="button"
                        onClick={() => toggleMoodTag(tag)}
                        className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                          selected
                            ? "border-wn-accent bg-wn-accent text-white"
                            : "border-wn-border bg-wn-surface text-wn-muted hover:text-wn-text"
                        }`}
                      >
                        {tag}
                      </button>
                    );
                  })}
                </div>
              </div>

              <textarea
                rows={2}
                value={moodNote}
                onChange={(e) => setMoodNote(e.target.value)}
                placeholder="Optional short note..."
                className="w-full rounded-xl border border-wn-border bg-wn-surface px-3.5 py-2 text-sm text-wn-text placeholder:text-wn-muted/70"
              />

              <div className="flex justify-end">
                <Button type="submit">
                  {editingMood ? "Update mood entry" : "Save mood check-in"}
                </Button>
              </div>
            </form>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Mood History</CardTitle>
              <Badge>{moods.length} entries</Badge>
            </CardHeader>
            {moods.length === 0 ? (
              <EmptyState
                title="No mood check-ins yet"
                description="Log your first check-in above to build your personal mood timeline."
              />
            ) : (
              <ul className="space-y-2.5">
                {moods.map((entry) => (
                  <li
                    key={entry.id}
                    className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-xl border border-wn-border bg-wn-elevated/35 p-3.5"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant="accent">
                          {entry.mood_level}/5 · {entry.mood_label}
                        </Badge>
                        <span className="text-xs text-wn-muted">{entry.local_date}</span>
                        {entry.tags.map((t) => (
                          <Badge key={t}>{t}</Badge>
                        ))}
                      </div>
                      {entry.note && <p className="text-sm text-wn-text">{entry.note}</p>}
                    </div>
                    <div className="flex items-center gap-1.5 shrink-0">
                      <Button
                        size="sm"
                        variant="ghost"
                        aria-label="Edit mood entry"
                        onClick={() => startEditMood(entry)}
                      >
                        <Edit3 className="h-3.5 w-3.5" aria-hidden="true" />
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        aria-label="Delete mood entry"
                        onClick={() => setConfirmDeleteMood(entry)}
                      >
                        <Trash2 className="h-3.5 w-3.5 text-wn-error" aria-hidden="true" />
                      </Button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}

      {/* TAB 2: PRIVATE JOURNAL */}
      {!loading && activeTab === "journal" && (
        <div className="space-y-5">
          <Card>
            <CardHeader>
              <div>
                <CardTitle>
                  {editingJournal ? "Edit Journal Entry" : "Private Journal"}
                </CardTitle>
                <CardDescription>
                  Distraction-free private writing. Never logged or shared.
                </CardDescription>
              </div>
              {editingJournal && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    setEditingJournal(null);
                    setJournalTitle("");
                    setJournalContent("");
                    setJournalTagsInput("");
                  }}
                >
                  Cancel edit
                </Button>
              )}
            </CardHeader>

            <form onSubmit={handleSaveJournal} className="space-y-3">
              <input
                type="text"
                value={journalTitle}
                onChange={(e) => setJournalTitle(e.target.value)}
                placeholder="Optional entry title..."
                className="w-full rounded-xl border border-wn-border bg-wn-surface px-3.5 py-2 text-sm text-wn-text placeholder:text-wn-muted/70"
              />
              <textarea
                rows={5}
                value={journalContent}
                onChange={(e) => setJournalContent(e.target.value)}
                placeholder="Write freely..."
                required
                className="w-full rounded-xl border border-wn-border bg-wn-surface px-3.5 py-2.5 text-sm text-wn-text placeholder:text-wn-muted/70"
              />
              <div className="flex flex-col sm:flex-row gap-3 sm:items-center sm:justify-between">
                <input
                  type="text"
                  value={journalTagsInput}
                  onChange={(e) => setJournalTagsInput(e.target.value)}
                  placeholder="Optional tags (comma separated, e.g. reflection, gratitude)"
                  className="flex-1 rounded-xl border border-wn-border bg-wn-surface px-3.5 py-2 text-xs text-wn-text placeholder:text-wn-muted/70"
                />
                <Button type="submit" disabled={!journalContent.trim()}>
                  {editingJournal ? "Save changes" : "Save journal entry"}
                </Button>
              </div>
            </form>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Journal History</CardTitle>
              <div className="relative w-full sm:w-64">
                <Search
                  className="h-3.5 w-3.5 text-wn-muted absolute left-3 top-1/2 -translate-y-1/2"
                  aria-hidden="true"
                />
                <input
                  type="search"
                  value={journalQuery}
                  onChange={(e) => setJournalQuery(e.target.value)}
                  placeholder="Search entries..."
                  className="w-full rounded-xl border border-wn-border bg-wn-surface pl-8 pr-3 py-1.5 text-xs text-wn-text"
                />
              </div>
            </CardHeader>

            {journals.length === 0 ? (
              <EmptyState
                title="No journal entries found"
                description={
                  journalQuery
                    ? "Try a different search keyword."
                    : "Write your first private thought above."
                }
              />
            ) : (
              <ul className="space-y-3">
                {journals.map((entry) => (
                  <li
                    key={entry.id}
                    className="rounded-xl border border-wn-border bg-wn-elevated/35 p-4 space-y-2"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <h3 className="text-sm font-semibold text-wn-text">
                          {entry.title || "Untitled Entry"}
                        </h3>
                        <p className="text-xs text-wn-muted">{entry.entry_date}</p>
                      </div>
                      <div className="flex items-center gap-1">
                        <Button
                          size="sm"
                          variant="ghost"
                          aria-label="Edit journal entry"
                          onClick={() => startEditJournal(entry)}
                        >
                          <Edit3 className="h-3.5 w-3.5" aria-hidden="true" />
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          aria-label="Delete journal entry"
                          onClick={() => setConfirmDeleteJournal(entry)}
                        >
                          <Trash2 className="h-3.5 w-3.5 text-wn-error" aria-hidden="true" />
                        </Button>
                      </div>
                    </div>
                    <p className="text-sm text-wn-text whitespace-pre-wrap">{entry.content}</p>
                    {entry.tags.length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {entry.tags.map((tag) => (
                          <Badge key={tag}>{tag}</Badge>
                        ))}
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}

      {/* TAB 3: BREATHING & MINDFULNESS TOOLKIT */}
      {!loading && activeTab === "toolkit" && (
        <div className="space-y-5">
          {activeExercise && (
            <Card className="border-wn-accent/40 bg-wn-accent/5">
              <CardHeader>
                <div>
                  <Badge variant="accent">{activeExercise.category}</Badge>
                  <CardTitle className="mt-1">{activeExercise.title}</CardTitle>
                  <CardDescription>{activeExercise.description}</CardDescription>
                </div>
                <span className="text-2xl font-semibold tabular-nums text-wn-accent">
                  {formatDuration(secondsRemaining)}
                </span>
              </CardHeader>

              <ol className="space-y-2 mb-4 text-sm text-wn-text">
                {activeExercise.instructions.map((step, idx) => {
                  const text =
                    typeof step === "string"
                      ? step
                      : `${step.label ?? step.phase ?? `Step ${idx + 1}`}: ${
                          step.text ?? step.instruction ?? ""
                        }`;
                  return (
                    <li
                      key={idx}
                      className="rounded-xl border border-wn-border bg-wn-surface px-3.5 py-2"
                    >
                      {text}
                    </li>
                  );
                })}
              </ol>

              <div className="flex flex-wrap items-center gap-2">
                <Button
                  size="sm"
                  onClick={() => setTimerRunning((prev) => !prev)}
                >
                  {timerRunning ? (
                    <>
                      <Pause className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Pause</span>
                    </>
                  ) : (
                    <>
                      <Play className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Start timer</span>
                    </>
                  )}
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    setTimerRunning(false);
                    setSecondsRemaining(activeExercise.duration_seconds);
                  }}
                >
                  <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Reset</span>
                </Button>
                <Button size="sm" variant="secondary" onClick={handleCompleteExercise}>
                  <CheckCircle2 className="h-3.5 w-3.5 text-wn-success" aria-hidden="true" />
                  <span>Finish &amp; log session</span>
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => {
                    setTimerRunning(false);
                    setActiveExercise(null);
                  }}
                >
                  Close
                </Button>
              </div>
            </Card>
          )}

          <div className="grid gap-4 md:grid-cols-2">
            {exercises.map((ex) => (
              <Card key={ex.id}>
                <CardHeader>
                  <div>
                    <Badge variant="accent">{ex.category}</Badge>
                    <CardTitle className="mt-1.5">{ex.title}</CardTitle>
                  </div>
                  <span className="text-xs text-wn-muted">
                    {formatDuration(ex.duration_seconds)}
                  </span>
                </CardHeader>
                <CardDescription>{ex.description}</CardDescription>
                <div className="mt-4">
                  <Button size="sm" variant="secondary" onClick={() => openExercisePlayer(ex)}>
                    <Play className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Begin exercise</span>
                  </Button>
                </div>
              </Card>
            ))}
          </div>

          {exerciseLogs.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Recent Completed Sessions</CardTitle>
                <Badge variant="success">{exerciseLogs.length} logged</Badge>
              </CardHeader>
              <ul className="space-y-2 text-xs">
                {exerciseLogs.slice(0, 5).map((log) => (
                  <li
                    key={log.id}
                    className="flex items-center justify-between rounded-xl border border-wn-border bg-wn-elevated/35 px-3 py-2"
                  >
                    <span className="font-medium text-wn-text">
                      {log.exercise_title ?? "Wellness Exercise"}
                    </span>
                    <span className="text-wn-muted">
                      {log.local_date} · {formatDuration(log.duration_seconds)}
                    </span>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      )}

      <SectionComingSoonBlock section="wellness" />
      <MedicalDisclaimer />

      {/* Delete Confirmations */}
      <Dialog
        open={Boolean(confirmDeleteMood)}
        onClose={() => setConfirmDeleteMood(null)}
        title="Delete mood entry?"
      >
        <p className="text-sm text-wn-muted mb-4">
          This mood check-in will be permanently removed from your history.
        </p>
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setConfirmDeleteMood(null)}>
            Cancel
          </Button>
          <Button
            variant="danger"
            onClick={async () => {
              if (!confirmDeleteMood) return;
              await deleteMood(confirmDeleteMood.id);
              setConfirmDeleteMood(null);
              await loadAll();
            }}
          >
            Delete
          </Button>
        </div>
      </Dialog>

      <Dialog
        open={Boolean(confirmDeleteJournal)}
        onClose={() => setConfirmDeleteJournal(null)}
        title="Delete journal entry?"
      >
        <p className="text-sm text-wn-muted mb-4">
          This private journal entry will be permanently deleted.
        </p>
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setConfirmDeleteJournal(null)}>
            Cancel
          </Button>
          <Button
            variant="danger"
            onClick={async () => {
              if (!confirmDeleteJournal) return;
              await deleteJournal(confirmDeleteJournal.id);
              setConfirmDeleteJournal(null);
              await loadAll();
            }}
          >
            Delete
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
