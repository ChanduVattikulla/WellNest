export type FeatureState = "available" | "coming_soon" | "planned";

export type SectionId =
  | "home"
  | "wellness"
  | "habits"
  | "progress"
  | "insights"
  | "profile"
  | "roadmap"
  | "privacy"
  | "about";

export interface FeatureItem {
  key: string;
  name: string;
  description: string;
  section: string;
  state: FeatureState;
  enabled: boolean;
}

export interface FeatureCatalogResponse {
  features: FeatureItem[];
}
