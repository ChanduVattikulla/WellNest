import type { Exercise, MoodEntry } from "./wellness";
import type { HabitDirection, HabitStatus, RoutineStepItem as RoutineStep, ScheduleType, TrackingType } from "./habits";

export type ProgressRange = "week" | "month";

export interface MoodDistributionItem {
  mood_level: number;
  mood_label: string;
  count: number;
}

export interface ProgressSummary {
  range: ProgressRange;
  window_start: string;
  window_end: string;
  active_days: number;
  mood_count: number;
  average_mood: number | null;
  mood_distribution: MoodDistributionItem[];
  journal_count: number;
  exercise_sessions: number;
  habit_completions: number;
  habit_scheduled_days: number;
  habit_completion_rate: number | null;
  active_streaks_count: number;
  longest_streak_overall: number;
}

export interface MoodTimelinePoint {
  date: string;
  average_mood: number | null;
  entry_count: number;
  min_mood?: number | null;
  max_mood?: number | null;
  latest_label?: string | null;
}

export interface MoodTimelineResponse {
  days: number;
  start_date: string;
  end_date: string;
  total_entries: number;
  overall_average: number | null;
  points: MoodTimelinePoint[];
  distribution?: MoodDistributionItem[];
}

export interface HeatmapDay {
  date: string;
  mood_count: number;
  journal_count: number;
  habit_completions: number;
  exercise_count: number;
  total_count: number;
  intensity: 0 | 1 | 2 | 3 | 4;
}

export interface HeatmapResponse {
  days: number;
  start_date: string;
  end_date: string;
  active_days: number;
  total_activities: number;
  items: HeatmapDay[];
}

export interface HabitProgressItem {
  habit_id: string;
  name: string;
  direction: HabitDirection;
  status: HabitStatus;
  tracking_type: TrackingType;
  schedule_type: ScheduleType;
  start_date: string;
  end_date: string | null;
  archived_from: string | null;
  current_streak: number;
  longest_streak: number;
  completion_rate: number;
  completed_count: number;
  scheduled_count: number;
  is_challenge: boolean;
  challenge_completed: boolean;
}

export interface HabitProgressResponse {
  items: HabitProgressItem[];
  active_habits_count: number;
  longest_streak_overall: number;
}

export interface AchievementItem {
  code: string;
  title: string;
  description: string;
  criteria_type: string;
  threshold: number;
  current_value: number;
  unlocked: boolean;
  unlocked_at: string | null;
}

export interface AchievementsResponse {
  unlocked_count: number;
  total_count: number;
  items: AchievementItem[];
}

export interface InsightObservation {
  key: string;
  category: string;
  text: string;
}

export interface InsightsSummary {
  window_start: string;
  window_end: string;
  mood_entries_count: number;
  average_mood: number | null;
  habits_completed_count: number;
  journal_entries_count: number;
  exercise_sessions_count: number;
  active_days_count: number;
  most_consistent_habit: {
    habit_id: string;
    name: string;
    completed_count: number;
    scheduled_count: number;
    completion_rate: number;
  } | null;
  observations: InsightObservation[];
}

export interface DashboardHabitTodayLog {
  log_date: string;
  completed: boolean;
  value: number | null;
  routine_progress: Record<string, boolean> | boolean[] | null;
  note: string | null;
}

export interface DashboardHabitItem {
  habit_id: string;
  name: string;
  description: string | null;
  direction: HabitDirection;
  status: HabitStatus;
  tracking_type: TrackingType;
  target_value: number | null;
  unit: string | null;
  routine_steps: RoutineStep[] | null;
  schedule_type: ScheduleType;
  current_streak: number;
  pause_starts_tomorrow: boolean;
  archive_starts_tomorrow: boolean;
  today_log: DashboardHabitTodayLog | null;
}

export interface DashboardJournalPreview {
  id: string;
  title: string | null;
  excerpt: string;
  entry_date: string;
  tags: string[];
  updated_at: string;
}

export interface DashboardWeeklyInsightPreview {
  window_start: string;
  window_end: string;
  mood_entries_count: number;
  habits_completed_count: number;
  average_mood: number | null;
  most_consistent_habit_name: string | null;
  headline: string;
}

export interface DashboardTodayResponse {
  today_local: string;
  timezone: string;
  greeting_name: string;
  today_moods: MoodEntry[];
  latest_mood: MoodEntry | null;
  today_habits: DashboardHabitItem[];
  daily_progress: {
    habits_completed_today: number;
    habits_total_today: number;
    completion_percentage: number;
    moods_logged_today: number;
    journals_written_today: number;
    exercises_completed_today: number;
  };
  latest_journal: DashboardJournalPreview | null;
  suggested_exercise: Exercise | null;
  weekly_insight_preview: DashboardWeeklyInsightPreview | null;
}
