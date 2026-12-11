import { ArrowUpRight } from "lucide-react";

import { useFeatureConfig } from "../../app/FeatureConfigContext";
import type { FeatureItem } from "../../types/features";
import { FeatureBadge } from "./FeatureBadge";

export function ComingSoonCard({ feature }: { feature: FeatureItem }) {
  const { openPreview } = useFeatureConfig();

  return (
    <button
      type="button"
      onClick={() => openPreview(feature)}
      className="group w-full text-left rounded-2xl border border-wn-border bg-wn-surface p-4 transition-colors hover:border-wn-accent/50 hover:bg-wn-elevated/60"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="space-y-1.5">
          <FeatureBadge state={feature.state} />
          <h3 className="text-sm font-semibold text-wn-text group-hover:text-wn-accent">
            {feature.name}
          </h3>
          <p className="text-xs text-wn-muted leading-relaxed">{feature.description}</p>
        </div>
        <ArrowUpRight
          className="h-4 w-4 shrink-0 text-wn-muted group-hover:text-wn-accent mt-1"
          aria-hidden="true"
        />
      </div>
    </button>
  );
}
