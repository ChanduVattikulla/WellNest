import { CheckSquare, Repeat, Target } from "lucide-react";

import { PageHeader } from "../components/layout/PageHeader";
import { SectionComingSoonBlock } from "../components/shared/SectionComingSoonBlock";
import { Badge } from "../components/ui/Badge";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { EmptyState } from "../components/ui/StateFeedback";

export function HabitsPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Habits"
        subtitle="Custom habits, independent schedules, pause periods, and time-limited challenges."
      />

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <CheckSquare className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>6 Tracking Types</CardTitle>
            </div>
            <Badge variant="default">Phase 5</Badge>
          </CardHeader>
          <CardDescription>
            Binary, quantity, duration, daily frequency, avoidance, and routine checklists.
          </CardDescription>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Repeat className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Schedule Versioning</CardTitle>
            </div>
            <Badge variant="default">Phase 5</Badge>
          </CardHeader>
          <CardDescription>
            Daily, weekday, custom weekly, or ISO weekly targets without rewriting history.
          </CardDescription>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Target className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Challenges &amp; Pauses</CardTitle>
            </div>
            <Badge variant="default">Phase 5</Badge>
          </CardHeader>
          <CardDescription>
            30-day or custom-duration challenges and non-punitive pause periods that freeze
            streaks.
          </CardDescription>
        </Card>
      </div>

      <EmptyState
        icon={<CheckSquare className="h-5 w-5" aria-hidden="true" />}
        title="No custom habits created yet"
        description="The custom habit builder and schedule-aware daily checklist will activate in Phase 5 after user accounts and PostgreSQL migrations are live."
      />

      <SectionComingSoonBlock section="habits" />
    </div>
  );
}
