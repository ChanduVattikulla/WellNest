import { ArrowLeft } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { PageHeader } from "../components/layout/PageHeader";
import { MedicalDisclaimer } from "../components/shared/MedicalDisclaimer";
import { Button } from "../components/ui/Button";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";

export function PrivacyPage() {
  const navigate = useNavigate();
  return (
    <div className="min-h-screen bg-wn-bg text-wn-text p-6">
      <div className="mx-auto max-w-3xl space-y-6">
        <PageHeader
          title="Privacy & Data Handling"
          subtitle="How WellNest protects your private thoughts, mood records, and habit history."
          action={
            <Button variant="ghost" size="sm" onClick={() => navigate(-1)}>
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              <span>Back</span>
            </Button>
          }
        />

        <Card>
          <CardHeader>
            <CardTitle>Core Privacy Commitments</CardTitle>
          </CardHeader>
          <ul className="space-y-2.5 text-sm text-wn-muted list-disc pl-5">
            <li>All mood entries, journal text, and habit logs belong strictly to your account.</li>
            <li>Private journal text and mood notes are excluded from application logs and error responses.</li>
            <li>You can export your complete dataset as JSON or permanently delete your account.</li>
            <li>Passwords are protected with Argon2id hashing and HttpOnly session cookies.</li>
          </ul>
        </Card>

        <MedicalDisclaimer />
      </div>
    </div>
  );
}

export function AboutPage() {
  const navigate = useNavigate();
  return (
    <div className="min-h-screen bg-wn-bg text-wn-text p-6">
      <div className="mx-auto max-w-3xl space-y-6">
        <PageHeader
          title="About WellNest"
          subtitle="Track less. Understand more. Build better routines."
          action={
            <Button variant="ghost" size="sm" onClick={() => navigate(-1)}>
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              <span>Back</span>
            </Button>
          }
        />

        <Card>
          <CardHeader>
            <CardTitle>Product Philosophy</CardTitle>
          </CardHeader>
          <CardDescription>
            WellNest is designed to feel calm, predictable, and honest—combining quick mood
            check-ins, private journaling, custom schedule-aware habits, and mindful exercises
            without guilt-driven streaks or fabricated analytics.
          </CardDescription>
        </Card>

        <MedicalDisclaimer />
      </div>
    </div>
  );
}
