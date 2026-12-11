import { BookOpen, Smile, Wind } from "lucide-react";

import { PageHeader } from "../components/layout/PageHeader";
import { MedicalDisclaimer } from "../components/shared/MedicalDisclaimer";
import { SectionComingSoonBlock } from "../components/shared/SectionComingSoonBlock";
import { Badge } from "../components/ui/Badge";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { EmptyState } from "../components/ui/StateFeedback";

export function WellnessPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Wellness"
        subtitle="Mood tracking, private journaling, and calm breathing exercises."
      />

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Smile className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Mood Tracker</CardTitle>
            </div>
            <Badge variant="default">Phase 4</Badge>
          </CardHeader>
          <CardDescription>
            5-point neutral mood check-ins, optional feeling tags, and timeline history.
          </CardDescription>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <BookOpen className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Private Journal</CardTitle>
            </div>
            <Badge variant="default">Phase 4</Badge>
          </CardHeader>
          <CardDescription>
            Distraction-free writing with tags, keyword search, and private user isolation.
          </CardDescription>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Wind className="h-5 w-5 text-wn-accent" aria-hidden="true" />
              <CardTitle>Breathing &amp; Mindfulness</CardTitle>
            </div>
            <Badge variant="default">Phase 7</Badge>
          </CardHeader>
          <CardDescription>
            Guided breathing pacers, grounding routines, and optional session logging.
          </CardDescription>
        </Card>
      </div>

      <EmptyState
        icon={<Smile className="h-5 w-5" aria-hidden="true" />}
        title="No wellness entries recorded yet"
        description="Mood entries, private journal history, and exercise logs connect once authentication and database migrations are completed in Phases 3–7."
      />

      <SectionComingSoonBlock section="wellness" />

      <MedicalDisclaimer />
    </div>
  );
}
