import type { FeatureCatalogResponse } from "../types/features";

export interface HealthStatus {
  status: string;
  database: string;
  environment?: string;
  detail?: string;
}

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ?? "";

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
  const response = await fetch(`${API_BASE_URL}/api/v1/features`, {
    method: "GET",
    credentials: "include",
    signal,
  });

  if (!response.ok) {
    throw new Error(`Failed to load feature configuration (HTTP ${response.status}).`);
  }
  return (await response.json()) as FeatureCatalogResponse;
}
