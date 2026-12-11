import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import { fetchFeatureCatalog } from "../services/api";
import type { FeatureItem } from "../types/features";

interface FeatureConfigContextValue {
  features: FeatureItem[];
  loading: boolean;
  error: string | null;
  previewFeature: FeatureItem | null;
  openPreview: (feature: FeatureItem) => void;
  closePreview: () => void;
  getSectionFeatures: (section: string) => FeatureItem[];
}

const FeatureConfigContext = createContext<FeatureConfigContextValue | null>(null);

export function FeatureConfigProvider({ children }: { children: ReactNode }) {
  const [features, setFeatures] = useState<FeatureItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [previewFeature, setPreviewFeature] = useState<FeatureItem | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchFeatureCatalog(controller.signal)
      .then((res) => {
        setFeatures(res.features);
        setError(null);
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        setError("Feature availability could not be fetched from the backend API.");
      })
      .finally(() => {
        setLoading(false);
      });

    return () => controller.abort();
  }, []);

  const value = useMemo<FeatureConfigContextValue>(
    () => ({
      features,
      loading,
      error,
      previewFeature,
      openPreview: (feature) => setPreviewFeature(feature),
      closePreview: () => setPreviewFeature(null),
      getSectionFeatures: (section: string) =>
        features.filter((f) => f.section === section),
    }),
    [features, loading, error, previewFeature]
  );

  return (
    <FeatureConfigContext.Provider value={value}>
      {children}
    </FeatureConfigContext.Provider>
  );
}

export function useFeatureConfig(): FeatureConfigContextValue {
  const ctx = useContext(FeatureConfigContext);
  if (!ctx) {
    throw new Error("useFeatureConfig must be used within FeatureConfigProvider");
  }
  return ctx;
}
