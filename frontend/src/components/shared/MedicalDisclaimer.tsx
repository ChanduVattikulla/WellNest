import { ShieldCheck } from "lucide-react";

export function MedicalDisclaimer() {
  return (
    <aside
      aria-label="Wellness tool notice"
      className="flex items-start gap-2.5 rounded-xl border border-wn-border bg-wn-elevated/60 px-3.5 py-2.5 text-xs text-wn-muted"
    >
      <ShieldCheck className="h-4 w-4 shrink-0 text-wn-accent mt-0.5" aria-hidden="true" />
      <p>
        WellNest is a personal wellness and self-reflection tool. It is not a medical
        diagnosis, treatment, or emergency service.
      </p>
    </aside>
  );
}
