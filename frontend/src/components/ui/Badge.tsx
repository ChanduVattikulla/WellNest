import type { ReactNode } from "react";

export type BadgeVariant =
  | "default"
  | "accent"
  | "success"
  | "warning"
  | "comingSoon"
  | "planned";

const BADGE_CLASSES: Record<BadgeVariant, string> = {
  default: "bg-wn-elevated text-wn-muted border-wn-border",
  accent: "bg-wn-accent/10 text-wn-accent border-wn-accent/25",
  success: "bg-wn-success/10 text-wn-success border-wn-success/25",
  warning: "bg-wn-warning/10 text-wn-warning border-wn-warning/25",
  comingSoon: "bg-wn-accent-soft/15 text-wn-accent border-wn-accent/30",
  planned: "bg-wn-elevated text-wn-muted border-wn-border",
};

export function Badge({
  variant = "default",
  children,
  className = "",
}: {
  variant?: BadgeVariant;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${BADGE_CLASSES[variant]} ${className}`}
    >
      {children}
    </span>
  );
}
