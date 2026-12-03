import type { ResearchRoute } from "./navigation";
import type { InstrumentSymbolName } from "../ui/InstrumentSymbol";
export type Product = {
  id: "engine" | "cloud" | "intelligence" | "ricci" | "skills";
  name: string;
  status: string;
  description: string;
  scope: string;
  action?: { label: string; surface: ResearchRoute["surface"] };
};
export const PRODUCTS: readonly Product[] = [
  {
    id: "engine",
    name: "Nisayon Engine",
    status: "Developer preview",
    description:
      "Test robot changes and share verifiable evidence.",
    scope:
      "SDK 0.2.0: bounded Python checks. Native Lab protocols require current source. Deployment remains unresolved.",
    action: { label: "Explore Engine", surface: "develop" },
  },
  {
    id: "cloud",
    name: "Nisayon Cloud",
    status: "Planned",
    description:
      "Programmable experiments for robotics teams.",
    scope:
      "CPU/GPU campaigns · private runners · shared evidence · model and policy comparison · continuous qualification.",
  },
  {
    id: "intelligence",
    name: "Ricci Intelligence",
    status: "In research",
    description: "General-purpose physical intelligence for robots.",
    scope:
      "Perception, prediction, control and adaptation across robot bodies. Embedded tools and an API are planned.",
  },
  {
    id: "ricci",
    name: "Ricci",
    status: "Hardware concept",
    description:
      "A humanoid whose body and intelligence are designed together.",
    scope:
      "Unitree G1 is a research reference. Ricci hardware remains unvalidated.",
  },
  {
    id: "skills",
    name: "Nisayon Skills",
    status: "Planned",
    description: "Transfer robot skills with evidence of where they work.",
    scope: "A planned workflow for carrying evidence across changes in robots and operating conditions.",
  },
];
export const EXPERIENCES: readonly {
  name: string;
  surface: ResearchRoute["surface"];
  description: string;
}[] = [
  {
    name: "Laboratory",
    surface: "lab",
    description: "Retained replay · local contact protocols",
  },
  {
    name: "Developers",
    surface: "develop",
    description: "SDK, quickstart and portable evidence",
  },
  {
    name: "Ricci Research Exhibit",
    surface: "concepts",
    description: "Concept body · reference simulation",
  },
];
export const HOME_LINKS: readonly {
  name: string;
  surface: ResearchRoute["surface"];
  symbol: InstrumentSymbolName;
  description: string;
}[] = [
  {
    name: "Products",
    surface: "products",
    symbol: "products",
    description: "Products and availability",
  },
  {
    name: "Laboratory",
    surface: "lab",
    symbol: "lab",
    description: "Open the laboratory hall",
  },
  {
    name: "Ricci",
    surface: "concepts",
    symbol: "view",
    description: "Ricci research exhibit",
  },
];
