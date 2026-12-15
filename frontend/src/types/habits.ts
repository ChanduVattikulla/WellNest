export type HabitDirection = "build" | "reduce";
export type HabitStatus = "active" | "paused" | "archived";
export type TrackingType =
  | "binary"
  | "quantity"
  | "duration"
  | "frequency"
  | "avoidance"
  | "routine";
export type ScheduleType = "daily" | "weekdays" | "custom_weekly" | "weekly_target";

export interface RoutineStepItem {
  id: string;
  title: string;
  required: boolean;
}

export interface HabitScheduleVersion {
  id: string;
  habit_id?: string;
  effective_from: string;
  effective_to: string | null;
  tracking_type: TrackingType;
  target_value: number | null;
  unit: string | null;
  routine_steps: RoutineStepItem[] | null;
  schedule_type: ScheduleType;
  schedule_days: number[];
  weekly_target_count: number | null;
  created_at?: string;
}

export interface HabitPausePeriod {
  id: string;
  paused_from: string;
  paused_to: string | null;
  created_at?: string;
}

export interface HabitLog {
  id: string;
  habit_id: string;
  schedule_version_id?: string;
  log_date: string;
  completed: boolean;
  value: number | null;
  routine_progress: Record<string, boolean> | null;
  note: string | null;
  timezone_at_log?: string;
  logged_at: string;
}

export interface WeeklyProgressSummary {
  week_start: string;
  week_end: string;
  completed_count: number;
  target_count: number;
  remaining_count: number;
  is_week_complete: boolean;
}

export interface ChallengeSummary {
  is_challenge: boolean;
  challenge_days: number | null;
  start_date: string;
  end_date: string | null;
  completed_days: number;
  scheduled_days_total: number;
  scheduled_days_elapsed: number;
  remaining_scheduled_days: number;
  completion_rate: number;
  has_ended: boolean;
}

export interface Habit {
  id: string;
  name: string;
  description: string | null;
  direction: HabitDirection;
  status: HabitStatus;
  start_date: string;
  end_date: string | null;
  archived_from: string | null;
  challenge_days: number | null;
  current_schedule: HabitScheduleVersion;
  active_pause: HabitPausePeriod | null;
  today_log: HabitLog | null;
  is_due_today: boolean;
  is_paused_today: boolean;
  pause_starts_tomorrow: boolean;
  archived_starts_tomorrow: boolean;
  current_streak: number;
  longest_streak: number;
  completion_rate: number;
  schedule_effective_from: string | null;
  weekly_progress: WeeklyProgressSummary | null;
  challenge_summary: ChallengeSummary | null;
  created_at: string;
  updated_at: string;
}

export interface HabitListResponse {
  items: Habit[];
  today_local: string;
  due_today_count: number;
  completed_today_count: number;
}

export interface HabitCalendarDay {
  date: string;
  scheduled: boolean;
  paused: boolean;
  completed: boolean;
  partial: boolean;
  log: HabitLog | null;
}

export interface HabitDetail extends Habit {
  schedule_versions: HabitScheduleVersion[];
  pause_periods: HabitPausePeriod[];
  logs: HabitLog[];
  calendar_history: HabitCalendarDay[];
}

export interface HabitCreatePayload {
  name: string;
  description?: string | null;
  direction: HabitDirection;
  start_date?: string;
  end_date?: string | null;
  challenge_days?: number | null;
  tracking_type: TrackingType;
  target_value?: number | null;
  unit?: string | null;
  routine_steps?: ({ id?: string; title: string; required?: boolean } | string)[] | null;
  schedule_type: ScheduleType;
  schedule_days?: number[];
  weekly_target_count?: number | null;
}

export interface HabitUpdatePayload {
  name?: string;
  description?: string | null;
  end_date?: string | null;
  challenge_days?: number | null;
  tracking_type?: TrackingType;
  target_value?: number | null;
  unit?: string | null;
  routine_steps?: ({ id?: string; title: string; required?: boolean } | string)[] | null;
  schedule_type?: ScheduleType;
  schedule_days?: number[];
  weekly_target_count?: number | null;
}

export interface HabitLogUpsertPayload {
  completed?: boolean;
  value?: number | null;
  routine_progress?: Record<string, boolean> | string[] | boolean[] | null;
  note?: string | null;
}

export interface HabitLogUpsertResponse {
  log: HabitLog;
  habit: Habit;
}
