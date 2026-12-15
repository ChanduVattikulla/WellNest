import { useState, type FormEvent } from "react";
import { ArrowRight, Sparkles } from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../app/AuthContext";
import { MedicalDisclaimer } from "../components/shared/MedicalDisclaimer";
import { Button } from "../components/ui/Button";
import { Card, CardDescription, CardHeader, CardTitle } from "../components/ui/Card";
import { Input } from "../components/ui/Input";
import { ErrorBanner } from "../components/ui/StateFeedback";
import { ApiError } from "../services/api";

export function LoginPage() {
  const { loginUser, demoLoginUser } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const state = location.state as { from?: { pathname?: string }; notice?: string } | null;
  const redirectTo = state?.from?.pathname || "/";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!email.trim() || !email.includes("@")) {
      setError("Please enter a valid email address.");
      return;
    }
    if (!password) {
      setError("Please enter your password.");
      return;
    }

    setSubmitting(true);
    try {
      await loginUser({ email: email.trim(), password });
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Unable to sign in right now.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemoLogin = async () => {
    setError(null);
    setDemoLoading(true);
    try {
      await demoLoginUser();
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Demo login unavailable right now.");
    } finally {
      setDemoLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-wn-bg text-wn-text flex items-center justify-center p-4">
      <div className="w-full max-w-md space-y-5">
        <div className="text-center space-y-1">
          <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-2xl bg-wn-accent">
            <img src="/guru-white.png" alt="" className="h-6 w-6" aria-hidden="true" />
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">Sign in to WellNest</h1>
          <p className="text-sm text-wn-muted">Track less. Understand more. Build better routines.</p>
        </div>

        <Card>
          <CardHeader>
            <div>
              <CardTitle>Welcome back</CardTitle>
              <CardDescription>Access your private journal, moods, and custom habits.</CardDescription>
            </div>
          </CardHeader>

          {state?.notice && (
            <div className="mb-4 rounded-xl border border-wn-accent/30 bg-wn-accent/10 p-3 text-xs text-wn-text">
              {state.notice}
            </div>
          )}

          {error && (
            <div className="mb-4">
              <ErrorBanner message={error} />
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              label="Email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              required
            />
            <Input
              label="Password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              required
            />
            <Button type="submit" className="w-full" disabled={submitting || demoLoading}>
              <span>{submitting ? "Signing in..." : "Sign in"}</span>
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Button>
          </form>

          <div className="my-4 flex items-center gap-3">
            <div className="h-px flex-1 bg-wn-border" />
            <span className="text-xs text-wn-muted">or</span>
            <div className="h-px flex-1 bg-wn-border" />
          </div>

          <Button
            variant="secondary"
            className="w-full"
            onClick={handleDemoLogin}
            disabled={submitting || demoLoading}
          >
            <Sparkles className="h-4 w-4 text-wn-accent" aria-hidden="true" />
            <span>{demoLoading ? "Entering Demo..." : "Continue with Demo Account"}</span>
          </Button>

          <p className="mt-4 text-center text-xs text-wn-muted">
            New to WellNest?{" "}
            <Link to="/register" className="font-medium text-wn-accent hover:underline">
              Create an account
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
