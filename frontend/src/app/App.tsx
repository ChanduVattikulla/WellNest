import { useEffect, useState, type ReactNode } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";

import { AuthProvider, useAuth } from "./AuthContext";
import { FeatureConfigProvider } from "./FeatureConfigContext";
import { ThemeProvider } from "./ThemeContext";
import { AppShell } from "../components/layout/AppShell";
import { ComingSoonModal } from "../components/shared/ComingSoonModal";
import { LoadingState } from "../components/ui/StateFeedback";
import { HabitsPage } from "../pages/HabitsPage";
import { HomePage } from "../pages/HomePage";
import { InsightsPage } from "../pages/InsightsPage";
import { AboutPage, PrivacyPage } from "../pages/LegalPages";
import { LoginPage } from "../pages/LoginPage";
import { ProfilePage } from "../pages/ProfilePage";
import { ProgressPage } from "../pages/ProgressPage";
import { RegisterPage } from "../pages/RegisterPage";
import { RoadmapPage } from "../pages/RoadmapPage";
import { WellnessPage } from "../pages/WellnessPage";
import { fetchHealthStatus, type HealthStatus } from "../services/api";

function ProtectedLayout({
  health,
  healthError,
  children,
}: {
  health: HealthStatus | null;
  healthError: string | null;
  children: ReactNode;
}) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="min-h-screen bg-wn-bg flex items-center justify-center p-6">
        <LoadingState message="Loading your WellNest session..." />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return (
    <AppShell health={health} healthError={healthError}>
      {children}
    </AppShell>
  );
}

function PublicOnlyRoute({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-wn-bg flex items-center justify-center p-6">
        <LoadingState message="Checking session..." />
      </div>
    );
  }
  if (user) {
    return <Navigate to="/" replace />;
  }
  return <>{children}</>;
}

function WellNestRoutes() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchHealthStatus(controller.signal)
      .then((result) => {
        setHealth(result);
        setHealthError(null);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setHealthError("Backend unreachable");
      });
    return () => controller.abort();
  }, []);

  return (
    <>
      <Routes>
        <Route
          path="/login"
          element={
            <PublicOnlyRoute>
              <LoginPage />
            </PublicOnlyRoute>
          }
        />
        <Route
          path="/register"
          element={
            <PublicOnlyRoute>
              <RegisterPage />
            </PublicOnlyRoute>
          }
        />
        <Route path="/privacy" element={<PrivacyPage />} />
        <Route path="/about" element={<AboutPage />} />

        <Route
          path="/"
          element={
            <ProtectedLayout health={health} healthError={healthError}>
              <HomePage />
            </ProtectedLayout>
          }
        />
        <Route
          path="/wellness"
          element={
            <ProtectedLayout health={health} healthError={healthError}>
              <WellnessPage />
            </ProtectedLayout>
          }
        />
        <Route
          path="/habits"
          element={
            <ProtectedLayout health={health} healthError={healthError}>
              <HabitsPage />
            </ProtectedLayout>
          }
        />
        <Route
          path="/progress"
          element={
            <ProtectedLayout health={health} healthError={healthError}>
              <ProgressPage />
            </ProtectedLayout>
          }
        />
        <Route
          path="/insights"
          element={
            <ProtectedLayout health={health} healthError={healthError}>
              <InsightsPage />
            </ProtectedLayout>
          }
        />
        <Route
          path="/profile"
          element={
            <ProtectedLayout health={health} healthError={healthError}>
              <ProfilePage />
            </ProtectedLayout>
          }
        />
        <Route
          path="/roadmap"
          element={
            <ProtectedLayout health={health} healthError={healthError}>
              <RoadmapPage />
            </ProtectedLayout>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <ComingSoonModal />
    </>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <ThemeProvider>
        <AuthProvider>
          <FeatureConfigProvider>
            <WellNestRoutes />
          </FeatureConfigProvider>
        </AuthProvider>
      </ThemeProvider>
    </BrowserRouter>
  );
}

export default App;
