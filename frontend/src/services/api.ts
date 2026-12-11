export interface HealthStatus {
  status: string;
  database: string;
  environment?: string;
  detail?: string;
}

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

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
