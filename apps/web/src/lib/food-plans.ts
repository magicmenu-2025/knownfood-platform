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
    allowance: "500 credits/month · 50/day · 10 RPM · batch max 5",
    terms: "For evaluation and non-commercial use. Cache responses for up to 24 hours.",
    start: "self_serve",
  },
  {
    id: "packs",
    name: "Prepaid credit packs",
    price: "$49 for 10,000 credits · $199 for 50,000 credits",
    allowance: "Valid for 12 months · no monthly commitment",
    terms: "A dedicated pack key carries unused credits until expiry. Up to 50 items per batch and 60 requests per minute.",
    start: "contact",
  },
  {
    id: "starter",
    name: "Starter",
    price: "$49 / month",
    allowance: "10,000 credits per month",
    terms: "Up to 50 items per batch and 60 requests per minute. Full PDS and ingredient DAG. UPF, clinical facets and knowingfood-mcp at launch.",
    start: "contact",
  },
  {
    id: "growth",
    name: "Growth",
    price: "$199 / month",
    allowance: "75,000 credits per month",
    terms: "100-item batches and 300 requests per minute. Recipe analysis, FSMA 204 and FDA/FSIS feeds at rollout. No Knowing.Food attribution required.",
    start: "contact",
  },
  {
    id: "scale",
    name: "Scale",
    price: "$499 / month",
    allowance: "350,000 credits per month",
    terms: "100-item batches and 600 requests per minute. RD reviews require a separately verified reviewer. Priority refresh and the 99.5% SLA are subject to a signed agreement.",
    start: "contact",
  },
  {
    id: "enterprise",
    name: "Enterprise / Founding Partner / Bulk Gold Sync",
    price: "$750–$2,750+/mo or $15K–$75K/yr",
    allowance: "1.5 million credits per month and up",
    terms: "API access includes 100-item batches and 600 requests per minute. Contact us for versioned S3 Parquet/JSONL snapshots, custom SKU crosswalk onboarding and a dedicated SLA.",
    start: "contact",
  },
];

export const commercialTerms = "Paid API records in canonical_core are clean-room verified as PUBLIC_DOMAIN_US_GOV, PUBLIC_FACTUAL_CLEAN or BRAND_CONTRIBUTED_COMMERCIAL. Paid plans include commercial caching and multi-tenant SaaS redistribution. Database controls isolate all ODbL records in odbl_isolated.";
export const evaluationRights = "Sandbox access is for non-commercial evaluation only. Cache responses for up to 24 hours.";
