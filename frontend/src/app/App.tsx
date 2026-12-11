import { useEffect, useState } from "react";

import { FeatureConfigProvider } from "./FeatureConfigContext";
import { ThemeProvider } from "./ThemeContext";
import { AppShell } from "../components/layout/AppShell";
import { ComingSoonModal } from "../components/shared/ComingSoonModal";
import { HabitsPage } from "../pages/HabitsPage";
import { HomePage } from "../pages/HomePage";
import { InsightsPage } from "../pages/InsightsPage";
import { AboutPage, PrivacyPage } from "../pages/LegalPages";
import { ProfilePage } from "../pages/ProfilePage";
import { ProgressPage } from "../pages/ProgressPage";
import { RoadmapPage } from "../pages/RoadmapPage";
import { WellnessPage } from "../pages/WellnessPage";
import { fetchHealthStatus, type HealthStatus } from "../services/api";
import type { SectionId } from "../types/features";

function WellNestShell() {
  const [activeSection, setActiveSection] = useState<SectionId>("home");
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

  const renderSection = () => {
    switch (activeSection) {
      case "home":
        return (
          <HomePage
            onNavigate={setActiveSection}
            health={health}
            healthError={healthError}
          />
        );
      case "wellness":
        return <WellnessPage />;
      case "habits":
        return <HabitsPage />;
      case "progress":
        return <ProgressPage />;
      case "insights":
        return <InsightsPage />;
      case "profile":
        return <ProfilePage onNavigate={setActiveSection} />;
      case "roadmap":
        return <RoadmapPage />;
      case "privacy":
        return <PrivacyPage onNavigate={setActiveSection} />;
      case "about":
        return <AboutPage onNavigate={setActiveSection} />;
    }
  };

  return (
    <>
      <AppShell
        activeSection={activeSection}
        onNavigate={setActiveSection}
        health={health}
        healthError={healthError}
      >
        {renderSection()}
      </AppShell>
      <ComingSoonModal />
    </>
  );
}

export function App() {
  return (
    <ThemeProvider>
      <FeatureConfigProvider>
        <WellNestShell />
      </FeatureConfigProvider>
    </ThemeProvider>
  );
}

export default App;
