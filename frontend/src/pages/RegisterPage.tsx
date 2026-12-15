import { useState, type FormEvent } from "react";
import { ArrowRight } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../app/AuthContext";
import { MedicalDisclaimer } from "../components/shared/MedicalDisclaimer";
import { Button } from "../components/ui/Button";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import { ErrorBanner } from "../components/ui/StateFeedback";
import { ApiError } from "../services/api";

export function RegisterPage() {
  const { registerUser } = useAuth();
  const navigate = useNavigate();

  const browserTz =
    Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [timezone, setTimezone] = useState(browserTz);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!displayName.trim()) {
      setError("Please enter your display name.");
      return;
    }
    if (!email.trim() || !email.includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }
    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      setError("Password must be at least 8 characters and include a letter and a number.");
      return;
    }

    setSubmitting(true);
    try {
      await registerUser({
        display_name: displayName.trim(),
        email: email.trim(),
        password,
        timezone: timezone.trim() || "UTC",
      });
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to create account right now.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="min-h-screen bg-wn-bg text-wn-text flex items-center justify-center p-4">
      <div className="w-full max-w-md space-y-5">
        <div className="text-center space-y-1">
          <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-2xl bg-wn-accent">
            <img src="/guru-white.png" alt="" className="h-6 w-6" aria-hidden="true" />
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">Create your WellNest</h1>
          <p className="text-sm text-wn-muted">Your moods, thoughts, and routines stay private to you.</p>
        </div>

        <Card>
          <CardHeader>
            <div>
              <CardTitle>Get started</CardTitle>
              <CardDescription>Free personal mental wellness &amp; habit workspace.</CardDescription>
            </div>
          </CardHeader>

          {error && (
            <div className="mb-4">
              <ErrorBanner message={error} />
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              label="Display name"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="Alex"
              required
            />
            <Input
              label="Email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="alex@example.com"
              required
            />
            <Input
              label="Password"
              type="password"
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              hint="At least 8 characters, including 1 letter and 1 number."
              required
            />
            <Input
              label="Timezone"
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
              hint="Used for accurate daily habit and mood calendar boundaries."
            />
            <Button type="submit" className="w-full" disabled={submitting}>
              <span>{submitting ? "Creating account..." : "Create account"}</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Button>
          </form>

          <p className="mt-4 text-center text-xs text-wn-muted">
            Already have an account?{" "}
            <Link to="/login" className="font-medium text-wn-accent hover:underline">
              Sign in
            </Link>
          </p>
        </Card>

        <div className="flex justify-center gap-4 text-xs text-wn-muted">
          <Link to="/privacy" className="hover:underline">
            Privacy Policy
          </Link>
          <Link to="/about" className="hover:underline">
            About WellNest
          </Link>
        </div>

        <MedicalDisclaimer />
      </div>
    </main>
  );
}
