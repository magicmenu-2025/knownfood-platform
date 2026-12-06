type FoodPlan = {
  id: string;
  name: string;
  price: string;
  allowance: string;
  terms: string;
  start: "self_serve" | "contact";
};

export const foodPlans: readonly FoodPlan[] = [
  {
    id: "sandbox",
    name: "Developer Sandbox",
    price: "$0",
    allowance: "5,000 calls per month · 60 per minute",
    terms: "For evaluation and non-commercial use. Cache responses for up to 24 hours.",
    start: "self_serve",
  },
  {
    id: "packs",
    name: "Prepaid credit packs",
    price: "$49 for 10,000 credits · $199 for 50,000 credits",
    allowance: "Valid for 12 months · no monthly commitment",
    terms: "Commercial agreement",
    start: "contact",
  },
  {
    id: "starter",
    name: "Starter",
    price: "$49 / month",
    allowance: "10,000 credits per month",
    terms: "Commercial agreement",
    start: "contact",
  },
  {
    id: "growth",
    name: "Growth",
    price: "$199 / month",
    allowance: "75,000 credits per month",
    terms: "Commercial agreement",
    start: "contact",
  },
  {
    id: "scale",
    name: "Scale",
    price: "$499 / month",
    allowance: "350,000 credits per month",
    terms: "Commercial agreement · SLA",
    start: "contact",
  },
  {
    id: "enterprise",
    name: "Enterprise",
    price: "Custom",
    allowance: "1.5 million credits per month and up",
    terms: "Custom SKU crosswalk onboarding · dedicated SLA",
    start: "contact",
  },
];

export const pilotPrice = "$500–$1,000 per month";
export const commercialTerms = "Paid plans come with a commercial agreement that covers caching and use inside multi-tenant software. Share-alike (ODbL) data is kept out of the commercial records.";
export const evaluationRights = "A free evaluation key grants access to the service. It does not grant redistribution rights. Rights under a paid plan are set by its commercial agreement.";
