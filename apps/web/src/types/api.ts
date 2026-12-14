// FastAPI projections at 99100c0. The embedded wire documents use the pinned OpenFood types.
import type { DagNode, DagEdge } from "./openfood/dag";
import type { DietProtocolV1, KitchenOpsV1 } from "./openfood";
import type { ComplianceAssertion, TelemetryEvent } from "./openfood/ops";
export type GraphNode = DagNode & {
  expanded_graph?: Graph;
  scaling_exponent?: number;
  output_mass_g?: number;
  max_particle_size_mm?: number;
  exit_criteria?: Record<string, unknown>;
};
export type Graph = { nodes: GraphNode[]; edges: DagEdge[] };
export type State = "CONTAINS" | "MAY_CONTAIN" | "UNKNOWN" | "FREE_FROM";
export interface Revision {
  id: string;
  dag_id: string;
  semver: string;
  content_hash_sha256: string;
  base_servings: number;
  graph: Graph;
  trust_tier: number;
  physics_audit?: { passed: boolean; missing_evidence: string[]; violations: unknown[] };
  lint_report: {
    errors: { message: string }[];
    warnings: { message: string }[];
    all_concepts_resolved: boolean;
  };
  nutrition_per_serving: Record<string, number>;
  allergens: Record<string, State>;
  avg_rating: number | null;
  rating_count: number;
  created_by: string;
  created_at: string;
  servings?: number;
}
export interface Dag {
  id: string;
  slug: string;
  canonical_uri: string;
  title: string;
  description: string;
  parent_dag_id: string | null;
  fork_base_revision_id: string | null;
  current_revision_id: string;
  license: string;
  owner_id: string;
  created_at: string;
  revision: Revision;
}
export interface Page<T> {
  items: T[];
  limit: number;
  offset: number;
}
export interface Bound {
  minimum?: number;
  maximum?: number;
}
export interface Diet {
  id: string;
  slug: string;
  canonical_uri: string;
  semver: string;
  title: string;
  track: "CLINICAL_REMEDIATION" | "PROACTIVE_FLOURISHING";
  trust_tier: number;
  evidence_grade: string;
  issuing_body: string;
  citations: { title: string; uri: string }[];
  rules: {
    per_meal_nutrient_envelope: Record<string, Bound>;
    banned_additives?: string[];
    iddsi?: { food_level?: number };
    max_upf_score?: number;
    [key: string]: unknown;
  };
  fhir_mappings?: {
    fhir_version: string;
    to_fhir_r4?: Coding[];
    from_fhir_r4?: Coding[];
  };
  diet_v1: DietProtocolV1;
  attestations: unknown[];
}
export interface Coding {
  code: string;
  code_system_uri: string;
  fhir_path: string;
}
export interface Conflict {
  nutrient: string;
  min_source: string;
  min_value: number;
  max_source: string;
  max_value: number;
  unit: string;
}
export interface Swap {
  node_id: string;
  from_concept_uri: string;
  to_concept_uri: string;
}
export interface Texture {
  node_id: string;
  max_particle_size_mm?: number;
  required_capability?: string;
}
export interface Evaluation {
  status:
    "NEEDS_RD_REVIEW" | "COMPLIANT" | "ADAPTED_COMPLIANT" | "INCOMPATIBLE";
  conflicts: Conflict[];
  adapted_dag_json: Graph | null;
  applied_substitutions: Swap[];
  iddsi_modifications: Texture[];
  nutrient_check_table: Record<
    string,
    Bound & { actual: number | null; passed: boolean }
  >;
  sourcing_requirements: {
    concept_uri: string;
    quantity_si: number;
    unit_si: string;
    required_free_from_allergens: string[];
    banned_additives: string[];
  }[];
  violations?: unknown[];
  review_reasons?: unknown[];
}
export interface Verification {
  revision_id: string;
  valid: boolean;
  content_hash_valid: boolean;
  trust_tier: number;
  effective_trust_tier: number;
  valid_attestations: number;
  active_attestations: number;
}
export interface Changes {
  added: string[];
  removed: string[];
  changed: string[];
}
export interface Pull {
  id: string;
  title: string;
  rationale: string;
  target_dag_id: string;
  target_base_revision_id: string;
  source_revision_id: string;
  merged_revision_id: string | null;
  status: string;
  diff_summary: { nodes: Changes; edges: Changes };
}
export interface Zone {
  name: string;
  zone_id: string;
  allergen_isolated: boolean;
  certified_free_from: string[];
}
export interface Equipment {
  station_id: string;
  zone_id: string;
  capabilities: string[];
  max_batch_mass_g: number;
  capacity: number;
}
export interface Twin {
  id: string;
  name: string;
  zones: Zone[];
  equipment: Equipment[];
  kitchen_type: string;
  gln: string;
  inventory: {
    lot_id: string;
    concept_uri: string;
    quantity_si: number;
    unit_si: string;
    certified_free_from: string[];
    certifications: string[];
    additives?: string[] | null;
    upf_score?: number | null;
    dietary_laws: string[];
  }[];
  geo: {
    corridor: string;
    time_zone: string;
    country_code: string;
    region_code: string;
    postal_code: string;
  };
  ops_v1: KitchenOpsV1;
}
export interface RunNode {
  id: string;
  type: string;
  order_ids: string[];
  zone_id: string;
  station_id?: string;
  mass_g?: number;
  step?: GraphNode;
}
export interface Allocation {
  order_quantity_si?: number;
  source: string;
  concept_uri: string;
  sku?: string;
  seller_id?: string;
  fulfillment_carrier_id?: string;
  channel_type?: string;
  lead_time_minutes?: number;
  delivery_fee_cents?: number;
  quantity_si: number;
  unit_si: string;
  qr_payload?: { traceability_lot_code: string; tlc_source_uri: string };
}
export interface Run {
  id: string;
  twin_id: string;
  status: string;
  orders: {
    order_id: string;
    dag_revision_id: string;
    recipe_uri: string;
    zone_id: string;
    nutrients: Record<string, number>;
  }[];
  merged_graph: { nodes: RunNode[]; edges: Graph["edges"] };
  sourcing_plan: { allocations: Allocation[]; unresolved_gaps: unknown[] };
  ops_v1: KitchenOpsV1[];
}
export type Audit = {
  status: string;
  assertions: (ComplianceAssertion & {
    passed: boolean;
    assertion_type: string;
    evidence_window: unknown;
  })[];
};
export type Reading = {
  event: TelemetryEvent;
  twin_id: string;
  measurement: "core" | "chamber" | "cabinet";
  protocol: "OPC_UA_30200" | "NAFEM_NDP" | "MATTER_1_3" | "MQTT_PROBE";
  sensor_id: string;
};
export type Observation = {
  resourceType: "Observation";
  status: string;
  identifier: { value: string; system: string }[];
  extension: { url: string; valueString: string }[];
  [key: string]: unknown;
};
export const fees = {
  ZERO_GUEST_FEE: [0, 12],
  HYBRID_SPLIT: [7, 5],
  PREPAID_EXPERIENCE: [14, 0],
} as const;
export type Pricing = keyof typeof fees;
export interface Prep {
  order_id: string;
  run_graph_id: string;
  allergen_zone: string;
  required_free_from: string[];
  swaps: Swap[];
  iddsi_checks: Texture[];
  adapted_steps: RunNode[];
  incoming: Allocation[];
  unresolved_gaps: unknown[];
  pricing_model: Pricing;
  guest_sourcing_surcharge_cents: number;
  restaurant_fee_cents: number;
  courier_routes?: unknown[];
}
export interface Handoff {
  twin_id: string;
  order_id: string;
  dag_revision_id: string;
  token: string;
  servings: number;
  lead_time_budget_minutes: number;
  reservation: {
    reservation_ref: string;
    party_size: number;
    due_at: string;
    pricing_model: Pricing;
  };
}
