import { useFeatureConfig } from "../../app/FeatureConfigContext";
import { ComingSoonCard } from "./ComingSoonCard";
import { ErrorBanner, LoadingState } from "../ui/StateFeedback";

export function SectionComingSoonBlock({
  section,
  heading = "Coming Soon in Future Updates",
}: {
  section: string;
  heading?: string;
}) {
  const { getSectionFeatures, loading, error } = useFeatureConfig();
  const upcoming = getSectionFeatures(section).filter((f) => f.state === "coming_soon");

  if (loading) {
    return <LoadingState message="Loading feature availability..." />;
  }

  if (error) {
    return <ErrorBanner message={error} />;
  }

  if (upcoming.length === 0) {
    return null;
  }

  return (
    <section aria-label={heading} className="space-y-3 pt-2">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-wn-muted">
          {heading}
        </h2>
        <span className="text-xs text-wn-muted">Preview only</span>
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        {upcoming.map((feature) => (
          <ComingSoonCard key={feature.key} feature={feature} />
        ))}
      </div>
    </section>
  );
}
