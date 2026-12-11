import { Badge } from "../ui/Badge";
import type { FeatureState } from "../../types/features";

export function FeatureBadge({ state }: { state: FeatureState }) {
  if (state === "available") {
    return <Badge variant="success">Available in V1</Badge>;
  }
  if (state === "coming_soon") {
    return <Badge variant="comingSoon">Coming Soon</Badge>;
  }
  return <Badge variant="planned">Planned</Badge>;
}
