import { Sparkles } from "lucide-react";

import { useFeatureConfig } from "../../app/FeatureConfigContext";
import { Button } from "../ui/Button";
import { Dialog } from "../ui/Dialog";
import { FeatureBadge } from "./FeatureBadge";

export function ComingSoonModal() {
  const { previewFeature, closePreview } = useFeatureConfig();

  return (
    <Dialog
      open={Boolean(previewFeature)}
      onClose={closePreview}
      title={previewFeature?.name ?? "Feature Preview"}
    >
      {previewFeature && (
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <FeatureBadge state={previewFeature.state} />
            <span className="text-xs uppercase tracking-wider text-wn-muted">
              {previewFeature.section}
            </span>
          </div>

          <p className="text-sm text-wn-text leading-relaxed">
            {previewFeature.description}
          </p>

          <div className="flex items-start gap-3 rounded-xl border border-wn-accent/25 bg-wn-accent/5 p-3.5 text-sm text-wn-muted">
            <Sparkles className="h-4 w-4 shrink-0 text-wn-accent mt-0.5" aria-hidden="true" />
            <p>
              This feature is being developed for a future WellNest update. It is not
              available yet.
            </p>
          </div>

          <div className="flex justify-end pt-1">
            <Button variant="secondary" onClick={closePreview}>
              Close preview
            </Button>
          </div>
        </div>
      )}
    </Dialog>
  );
}
