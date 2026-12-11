import type { InputHTMLAttributes } from "react";

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  hint?: string;
  error?: string;
}

export function Input({ label, id, hint, error, className = "", ...props }: InputProps) {
  const inputId = id ?? label.toLowerCase().replace(/\s+/g, "-");
  return (
    <div className="space-y-1.5">
      <label htmlFor={inputId} className="block text-sm font-medium text-wn-text">
        {label}
      </label>
      <input
        id={inputId}
        className={`w-full rounded-xl border bg-wn-surface px-3.5 py-2 text-sm text-wn-text placeholder:text-wn-muted/70 ${
          error ? "border-wn-error" : "border-wn-border"
        } ${className}`}
        aria-invalid={Boolean(error)}
        {...props}
      />
      {hint && !error && <p className="text-xs text-wn-muted">{hint}</p>}
      {error && (
        <p role="alert" className="text-xs text-wn-error">
          {error}
        </p>
      )}
    </div>
  );
}
