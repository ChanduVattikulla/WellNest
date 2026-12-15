export type MoodLevel = 1 | 2 | 3 | 4 | 5;

export const MOOD_SCALE: {
  level: MoodLevel;
  label: string;
  shortDesc: string;
  colorClass: string;
}[] = [
  { level: 1, label: "Very Low", shortDesc: "Heavy or drained", colorClass: "bg-wn-elevated text-wn-text" },
  { level: 2, label: "Low", shortDesc: "Subdued or tired", colorClass: "bg-wn-elevated text-wn-text" },
  { level: 3, label: "Neutral", shortDesc: "Steady or balanced", colorClass: "bg-wn-accent/10 text-wn-text" },
  { level: 4, label: "Good", shortDesc: "Clear or upbeat", colorClass: "bg-wn-success/15 text-wn-text" },
  { level: 5, label: "Great", shortDesc: "Energized or peaceful", colorClass: "bg-wn-accent/20 text-wn-text" },
];

export const MOOD_TAGS = [
  "Calm",
  "Focused",
  "Tired",
  "Stressed",
  "Energized",
  "Grateful",
] as const;

export interface MoodEntry {
  id: string;
  mood_level: MoodLevel;
  mood_label: string;
  tags: string[];
  note: string | null;
  recorded_at: string;
  local_date: string;
  timezone_at_entry: string;
  created_at: string;
  updated_at: string;
}

export interface MoodListResponse {
  items: MoodEntry[];
  total: number;
}

export interface MoodCreatePayload {
  mood_level: MoodLevel;
  mood_label?: string;
  tags?: string[];
  note?: string | null;
}

export interface MoodUpdatePayload {
  mood_level?: MoodLevel;
  mood_label?: string;
  tags?: string[];
  note?: string | null;
}

export interface JournalEntry {
  id: string;
  title: string | null;
  content: string;
  tags: string[];
  entry_date: string;
  timezone_at_entry: string;
  created_at: string;
  updated_at: string;
}

export interface JournalListResponse {
  items: JournalEntry[];
  total: number;
}

export interface JournalCreatePayload {
  title?: string | null;
  content: string;
  tags?: string[];
}

export interface JournalUpdatePayload {
  title?: string | null;
  content?: string;
  tags?: string[];
}

export type ExerciseCategory = "breathing" | "mindfulness" | "relaxation";

export interface ExerciseStep {
  step?: number;
  phase?: string;
  label?: string;
  instruction?: string;
  text?: string;
  duration_seconds?: number | null;
}

export interface Exercise {
  id: string;
  slug: string;
  title: string;
  category: ExerciseCategory;
  description: string;
  duration_seconds: number;
  instructions: (string | ExerciseStep)[];
  is_active?: boolean;
}

export interface ExerciseListResponse {
  items: Exercise[];
}

export interface ExerciseLog {
  id: string;
  exercise_id: string;
  exercise_slug?: string;
  exercise_title?: string;
  exercise_category?: ExerciseCategory;
  completed_at: string;
  local_date: string;
  timezone_at_entry: string;
  duration_seconds: number;
  created_at: string;
}

export interface ExerciseLogListResponse {
  items: ExerciseLog[];
  total: number;
}
