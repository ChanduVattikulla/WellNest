import type { ReactNode } from "react";
import { AlertCircle, Loader2 } from "lucide-react";

export function LoadingState({ message = "Loading..." }: { message?: string }) {
  return (
    <div
      role="status"
      className="flex items-center gap-3 rounded-2xl border border-wn-border bg-wn-surface p-5 text-sm text-wn-muted"
    >
      <Loader2 className="h-4 w-4 animate-spin text-wn-accent" aria-hidden="true" />
      <span>{message}</span>
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="flex items-start gap-3 rounded-2xl border border-wn-error/30 bg-wn-error/10 p-4 text-sm text-wn-error"
    >
      <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" aria-hidden="true" />
      <span>{message}</span>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-wn-border bg-wn-surface/60 p-8 text-center">
      {icon && (
        <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-wn-elevated text-wn-accent">
          {icon}
        </div>
      )}
      <h3 className="text-sm font-semibold text-wn-text">{title}</h3>
      <p className="mt-1 max-w-sm text-sm text-wn-muted">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
