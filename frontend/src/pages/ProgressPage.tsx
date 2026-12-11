import { Award, BarChart3, Flame } from "lucide-react";

import { PageHeader } from "../components/layout/PageHeader";
import { SectionComingSoonBlock } from "../components/shared/SectionComingSoonBlock";
import { Badge } from "../components/ui/Badge";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { EmptyState } from "../components/ui/StateFeedback";

export function ProgressPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Progress"
        subtitle="Weekly and monthly summaries computed strictly from your recorded activity."
      />

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Mood Timeline &amp; Heatmap</CardTitle>
            </div>
            <Badge variant="default">Phase 6</Badge>
          </CardHeader>
          <CardDescription>
            Visualizes real mood check-ins and activity density with zero fabricated metrics.
          </CardDescription>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Flame className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Streaks &amp; Rates</CardTitle>
            </div>
            <Badge variant="default">Phase 6</Badge>
          </CardHeader>
          <CardDescription>
            Current active streaks, all-time longest streaks, and schedule-aware completion
            rates.
          </CardDescription>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Award className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Participation Milestones</CardTitle>
            </div>
            <Badge variant="default">Phase 6</Badge>
          </CardHeader>
          <CardDescription>
            Non-judgmental milestones celebrating consistency without penalizing difficult days.
          </CardDescription>
        </Card>
      </div>

      <EmptyState
        icon={<BarChart3 className="h-5 w-5" aria-hidden="true" />}
        title="No progress data to chart yet"
        description="Charts and heatmaps remain empty until you record real mood, journal, or habit entries—no placeholder analytics are ever displayed."
      />

      <SectionComingSoonBlock section="progress" />
    </div>
  );
}
