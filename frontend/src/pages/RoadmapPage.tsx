import { Compass } from "lucide-react";

import { useFeatureConfig } from "../app/FeatureConfigContext";
import { PageHeader } from "../components/layout/PageHeader";
import { FeatureBadge } from "../components/shared/FeatureBadge";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { ErrorBanner, LoadingState } from "../components/ui/StateFeedback";

export function RoadmapPage() {
  const { features, loading, error } = useFeatureConfig();
  const planned = features.filter((f) => f.state === "planned");

  return (
    <div className="space-y-6">
      <PageHeader
        title="Future Roadmap"
        subtitle="Longer-term expansion items planned beyond WellNest Version 1."
      />

      {loading && <LoadingState message="Loading planned roadmap..." />}
      {error && <ErrorBanner message={error} />}

      {!loading && !error && (
        <div className="grid gap-4 sm:grid-cols-2">
          {planned.map((item) => (
            <Card key={item.key}>
              <CardHeader>
                <div className="flex items-center gap-2">
                  <Compass className="h-4 w-4 text-wn-accent" aria-hidden="true" />
                  <CardTitle>{item.name}</CardTitle>
                </div>
                <FeatureBadge state={item.state} />
              </CardHeader>
              <CardDescription>{item.description}</CardDescription>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
