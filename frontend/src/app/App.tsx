import { useEffect, useState } from "react";
import { Activity, CheckCircle2, AlertCircle } from "lucide-react";

import { fetchHealthStatus, type HealthStatus } from "../services/api";

export function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    const controller = new AbortController();
    fetchHealthStatus(controller.signal)
      .then((result) => {
        setHealth(result);
        setError(null);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setError("Unable to reach backend /health endpoint.");
      })
      .finally(() => {
        setLoading(false);
      });

    return () => controller.abort();
  }, []);

  return (
    <main className="min-h-screen bg-surface-soft text-navy flex items-center justify-center p-6">
      <section className="w-full max-w-lg rounded-2xl bg-white border border-slate-200 p-8 shadow-sm">
        <div className="flex items-center gap-3 mb-4">
          <div className="h-10 w-10 rounded-xl bg-violet-primary/10 text-violet-primary flex items-center justify-center">
            <Activity className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-xl font-semibold tracking-tight">WellNest</h1>
            <p className="text-sm text-slate-600">Phase 1 — Project Foundation</p>
          </div>
        </div>

        <p className="text-sm text-slate-700 mb-6">
          Backend connectivity and database health status (live check against{" "}
          <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">/health</code>):
        </p>

        {loading && (
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
            Checking backend health...
          </div>
        )}

        {!loading && error && (
          <div
            role="alert"
            className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800"
          >
            <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        {!loading && !error && health && (
          <div
            className={`flex items-start gap-3 rounded-xl border p-4 text-sm ${
              health.status === "ok"
                ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                : "border-amber-200 bg-amber-50 text-amber-900"
            }`}
          >
            <CheckCircle2 className="h-5 w-5 shrink-0 mt-0.5" aria-hidden="true" />
            <div className="space-y-1">
              <p className="font-medium">API Status: {health.status}</p>
              <p>Database: {health.database}</p>
              {health.detail && <p className="text-xs opacity-90">Detail: {health.detail}</p>}
            </div>
          </div>
        )}
      </section>
    </main>
  );
}

export default App;
