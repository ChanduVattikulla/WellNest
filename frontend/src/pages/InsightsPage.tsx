import { Lightbulb } from "lucide-react";

import { PageHeader } from "../components/layout/PageHeader";
import { MedicalDisclaimer } from "../components/shared/MedicalDisclaimer";
import { SectionComingSoonBlock } from "../components/shared/SectionComingSoonBlock";
import { Badge } from "../components/ui/Badge";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { EmptyState } from "../components/ui/StateFeedback";

export function InsightsPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Insights"
        subtitle="Factual summaries from stored entries and honest previews of upcoming intelligence."
      />

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Lightbulb className="h-5 w-5 text-wn-accent" aria-hidden="true" />
            <CardTitle>Rule-Based Weekly Summaries</CardTitle>
          </div>
          <Badge variant="default">Phase 8</Badge>
        </CardHeader>
        <CardDescription>
          Reports exact weekly mood entry counts, habit completions, and your most consistent
          habit from real database records.
        </CardDescription>
        <div className="mt-4">
          <EmptyState
            title="No weekly insights generated yet"
            description="Once you record moods and habit completions, factual summaries will appear here."
          />
        </div>
      </Card>

      <SectionComingSoonBlock section="insights" heading="AI & Personalization Previews" />

      <MedicalDisclaimer />
    </div>
  );
}
