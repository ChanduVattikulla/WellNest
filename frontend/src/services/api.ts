import type {
  ChangePasswordPayload,
  DeleteAccountPayload,
  LoginPayload,
  RegisterPayload,
  UpdateProfilePayload,
  User,
} from "../types/auth";
import type { FeatureCatalogResponse } from "../types/features";
import type {
  Habit,
  HabitCreatePayload,
  HabitDetail,
  HabitListResponse,
  HabitLog,
  HabitLogUpsertPayload,
  HabitStatus,
  HabitUpdatePayload,
} from "../types/habits";
import type {
  AchievementsResponse,
  DashboardTodayResponse,
  HabitProgressResponse,
  HeatmapResponse,
  InsightsSummary,
  MoodTimelineResponse,
  ProgressRange,
  ProgressSummary,
} from "../types/progress";
import type {
  ExerciseListResponse,
  ExerciseLog,
  ExerciseLogListResponse,
  JournalCreatePayload,
  JournalEntry,
  JournalListResponse,
  JournalUpdatePayload,
  MoodCreatePayload,
  MoodEntry,
  MoodListResponse,
  MoodUpdatePayload,
} from "../types/wellness";

export interface HealthStatus {
  status: string;
  database: string;
  environment?: string;
  detail?: string;
}

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ?? "";

const UNSAFE_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);
const NO_REFRESH_PATHS = new Set([
  "/api/v1/auth/login",
  "/api/v1/auth/register",
  "/api/v1/auth/demo",
  "/api/v1/auth/refresh",
  "/api/v1/auth/logout",
]);

let memoryCsrfToken: string | null = null;
let sessionExpiredHandler: (() => void) | null = null;
let refreshInFlight: Promise<boolean> | null = null;

export function setSessionExpiredHandler(handler: (() => void) | null): void {
  sessionExpiredHandler = handler;
}

function getCookieValue(name: string): string | null {
  if (typeof document === "undefined") return null;
  const prefix = `${name}=`;
  const parts = document.cookie.split(";");
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return null;
}

export async function ensureCsrfToken(): Promise<string> {
  const cookieToken = getCookieValue("wellnest_csrf");
  if (cookieToken) {
    memoryCsrfToken = cookieToken;
    return cookieToken;
  }
  const response = await fetch(`${API_BASE_URL}/api/v1/auth/csrf`, {
    method: "GET",
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(response.status, "Unable to initialize CSRF protection.");
  }
  const data = (await response.json()) as { csrf_token: string };
  memoryCsrfToken = data.csrf_token;
  return data.csrf_token;
}

async function parseErrorDetail(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail) && body.detail.length > 0) {
      const first = body.detail[0] as { msg?: string };
      if (first?.msg) return first.msg;
    }
  } catch {
    // Ignore invalid JSON error bodies
  }
  return `Request failed (HTTP ${response.status}).`;
}

async function tryRefreshSession(): Promise<boolean> {
  if (refreshInFlight) return refreshInFlight;
  refreshInFlight = (async () => {
    try {
      const csrf = await ensureCsrfToken();
      const res = await fetch(`${API_BASE_URL}/api/v1/auth/refresh`, {
        method: "POST",
        credentials: "include",
        headers: { "X-CSRF-Token": csrf },
      });
      return res.ok;
    } catch {
      return false;
    } finally {
      refreshInFlight = null;
    }
  })();
  return refreshInFlight;
}

async function apiRequest<T>(
  path: string,
  options: {
    method?: string;
    body?: unknown;
    signal?: AbortSignal;
    retryOn401?: boolean;
  } = {}
): Promise<T> {
  const method = (options.method ?? "GET").toUpperCase();
  const headers: Record<string, string> = {};

  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  if (UNSAFE_METHODS.has(method)) {
    const csrf = memoryCsrfToken && getCookieValue("wellnest_csrf")
      ? (getCookieValue("wellnest_csrf") as string)
      : await ensureCsrfToken();
    headers["X-CSRF-Token"] = csrf;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    credentials: "include",
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    signal: options.signal,
  });

  if (
    response.status === 401 &&
    options.retryOn401 !== false &&
    !NO_REFRESH_PATHS.has(path)
  ) {
    const refreshed = await tryRefreshSession();
    if (refreshed) {
      return apiRequest<T>(path, { ...options, retryOn401: false });
    }
    sessionExpiredHandler?.();
  }

  if (!response.ok) {
    throw new ApiError(response.status, await parseErrorDetail(response));
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

// Health & Features
export async function fetchHealthStatus(signal?: AbortSignal): Promise<HealthStatus> {
  const response = await fetch(`${API_BASE_URL}/health`, {
    method: "GET",
    credentials: "include",
    signal,
  });
  const data = (await response.json()) as HealthStatus;
  if (!response.ok) {
    return {
      status: data.status ?? "degraded",
      database: data.database ?? "unavailable",
      detail: data.detail ?? `HTTP ${response.status}`,
      environment: data.environment,
    };
  }
  return data;
}

export async function fetchFeatureCatalog(signal?: AbortSignal): Promise<FeatureCatalogResponse> {
  return apiRequest<FeatureCatalogResponse>("/api/v1/features", { signal, retryOn401: false });
}

// Auth & Account
export async function registerAccount(payload: RegisterPayload): Promise<{ user: User }> {
  return apiRequest<{ user: User }>("/api/v1/auth/register", {
    method: "POST",
    body: payload,
  });
}

export async function loginAccount(payload: LoginPayload): Promise<{ user: User }> {
  return apiRequest<{ user: User }>("/api/v1/auth/login", {
    method: "POST",
    body: payload,
  });
}

export async function demoLoginAccount(): Promise<{ user: User }> {
  return apiRequest<{ user: User }>("/api/v1/auth/demo", {
    method: "POST",
  });
}

export async function logoutAccount(): Promise<void> {
  await apiRequest<{ detail: string }>("/api/v1/auth/logout", { method: "POST" });
}

export async function fetchCurrentUser(signal?: AbortSignal): Promise<User> {
  return apiRequest<User>("/api/v1/auth/me", { signal });
}

export async function changeAccountPassword(payload: ChangePasswordPayload): Promise<void> {
  await apiRequest<{ detail: string }>("/api/v1/auth/change-password", {
    method: "POST",
    body: payload,
  });
}

export async function updateUserProfile(payload: UpdateProfilePayload): Promise<User> {
  return apiRequest<User>("/api/v1/users/me", {
    method: "PATCH",
    body: payload,
  });
}

export async function exportUserArchive(): Promise<unknown> {
  return apiRequest<unknown>("/api/v1/users/me/export");
}

export async function deleteUserAccount(payload: DeleteAccountPayload): Promise<void> {
  await apiRequest<{ detail: string }>("/api/v1/users/me", {
    method: "DELETE",
    body: payload,
  });
}

// Dashboard
export async function fetchDashboardToday(signal?: AbortSignal): Promise<DashboardTodayResponse> {
  return apiRequest<DashboardTodayResponse>("/api/v1/dashboard/today", { signal });
}

// Moods
export async function listMoods(params?: {
  limit?: number;
  tag?: string;
}): Promise<MoodListResponse> {
  const query = new URLSearchParams();
  if (params?.limit) query.set("limit", String(params.limit));
  if (params?.tag) query.set("tag", params.tag);
  const qs = query.toString();
  return apiRequest<MoodListResponse>(`/api/v1/moods${qs ? `?${qs}` : ""}`);
}

export async function createMood(payload: MoodCreatePayload): Promise<MoodEntry> {
  return apiRequest<MoodEntry>("/api/v1/moods", { method: "POST", body: payload });
}

export async function updateMood(id: string, payload: MoodUpdatePayload): Promise<MoodEntry> {
  return apiRequest<MoodEntry>(`/api/v1/moods/${id}`, { method: "PATCH", body: payload });
}

export async function deleteMood(id: string): Promise<void> {
  await apiRequest<void>(`/api/v1/moods/${id}`, { method: "DELETE" });
}

// Journals
export async function listJournals(params?: {
  q?: string;
  tag?: string;
  limit?: number;
}): Promise<JournalListResponse> {
  const query = new URLSearchParams();
  if (params?.q) query.set("q", params.q);
  if (params?.tag) query.set("tag", params.tag);
  if (params?.limit) query.set("limit", String(params.limit));
  const qs = query.toString();
  return apiRequest<JournalListResponse>(`/api/v1/journals${qs ? `?${qs}` : ""}`);
}

export async function createJournal(payload: JournalCreatePayload): Promise<JournalEntry> {
  return apiRequest<JournalEntry>("/api/v1/journals", { method: "POST", body: payload });
}

export async function updateJournal(
  id: string,
  payload: JournalUpdatePayload
): Promise<JournalEntry> {
  return apiRequest<JournalEntry>(`/api/v1/journals/${id}`, {
    method: "PATCH",
    body: payload,
  });
}

export async function deleteJournal(id: string): Promise<void> {
  await apiRequest<void>(`/api/v1/journals/${id}`, { method: "DELETE" });
}

// Habits
export async function listHabits(statusFilter?: HabitStatus): Promise<HabitListResponse> {
  const qs = statusFilter ? `?status=${statusFilter}` : "";
  return apiRequest<HabitListResponse>(`/api/v1/habits${qs}`);
}

export async function createHabit(payload: HabitCreatePayload): Promise<Habit> {
  return apiRequest<Habit>("/api/v1/habits", { method: "POST", body: payload });
}

export async function getHabitDetail(id: string): Promise<HabitDetail> {
  return apiRequest<HabitDetail>(`/api/v1/habits/${id}`);
}

export async function updateHabit(id: string, payload: HabitUpdatePayload): Promise<Habit> {
  return apiRequest<Habit>(`/api/v1/habits/${id}`, { method: "PATCH", body: payload });
}

export async function deleteHabit(id: string): Promise<void> {
  await apiRequest<void>(`/api/v1/habits/${id}`, { method: "DELETE" });
}

export async function pauseHabit(id: string): Promise<Habit> {
  return apiRequest<Habit>(`/api/v1/habits/${id}/pause`, { method: "POST" });
}

export async function resumeHabit(id: string): Promise<Habit> {
  return apiRequest<Habit>(`/api/v1/habits/${id}/resume`, { method: "POST" });
}

export async function archiveHabit(id: string): Promise<Habit> {
  return apiRequest<Habit>(`/api/v1/habits/${id}/archive`, { method: "POST" });
}

export async function upsertHabitLog(
  habitId: string,
  logDate: string,
  payload: HabitLogUpsertPayload
): Promise<{ log: HabitLog; habit: Habit }> {
  return apiRequest<{ log: HabitLog; habit: Habit }>(
    `/api/v1/habits/${habitId}/logs/${logDate}`,
    { method: "PUT", body: payload }
  );
}

export async function deleteHabitLog(habitId: string, logDate: string): Promise<void> {
  await apiRequest<void>(`/api/v1/habits/${habitId}/logs/${logDate}`, { method: "DELETE" });
}

// Wellness Toolkit
export async function listExercises(): Promise<ExerciseListResponse> {
  return apiRequest<ExerciseListResponse>("/api/v1/exercises");
}

export async function logExerciseCompletion(
  exerciseId: string,
  durationSeconds?: number
): Promise<ExerciseLog> {
  return apiRequest<ExerciseLog>(`/api/v1/exercises/${exerciseId}/logs`, {
    method: "POST",
    body: durationSeconds ? { duration_seconds: durationSeconds } : {},
  });
}

export async function listExerciseLogs(): Promise<ExerciseLogListResponse> {
  return apiRequest<ExerciseLogListResponse>("/api/v1/exercises/logs?limit=20");
}

// Progress & Insights
export async function fetchProgressSummary(range: ProgressRange): Promise<ProgressSummary> {
  return apiRequest<ProgressSummary>(`/api/v1/progress/summary?range=${range}`);
}

export async function fetchMoodTimeline(days = 30): Promise<MoodTimelineResponse> {
  return apiRequest<MoodTimelineResponse>(`/api/v1/progress/mood-timeline?days=${days}`);
}

export async function fetchHeatmap(days = 90): Promise<HeatmapResponse> {
  return apiRequest<HeatmapResponse>(`/api/v1/progress/heatmap?days=${days}`);
}

export async function fetchProgressHabits(): Promise<HabitProgressResponse> {
  return apiRequest<HabitProgressResponse>("/api/v1/progress/habits");
}

export async function fetchAchievements(): Promise<AchievementsResponse> {
  return apiRequest<AchievementsResponse>("/api/v1/progress/achievements");
}

export async function fetchInsightsSummary(): Promise<InsightsSummary> {
  return apiRequest<InsightsSummary>("/api/v1/insights/summary");
}
