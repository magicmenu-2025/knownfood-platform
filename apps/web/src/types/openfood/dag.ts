// Generated from the JSON Schema. Run make codegen to update.

export type DagNode = IngredientNode | ProcessNode | SubRecipeNode | ConsumptionNode;
export type SiUnit = "g" | "ml" | "each";
export type HardwareCapability =
  | "DRY_HEAT"
  | "STEAM"
  | "COMBI_HEAT"
  | "INDUCTION"
  | "MICROWAVE"
  | "PRESSURE_COOK"
  | "BLEND"
  | "CHILL"
  | "FREEZE"
  | "MIX"
  | "HOLD_HOT"
  | "HOLD_COLD"
  | "MANUAL_PREP"
  | "VENTILATION"
  | "THERMOMETER";
export type DagEdge = PrecedesEdge | WindowEdge | SubstituteEdge;

export interface RecipeDAGRevisionV1 {
  revision_id: string;
  recipe_uri: string;
  name: string;
  version: string;
  license: "CC-BY-SA-4.0" | "CC0-1.0";
  content_hash_sha256: string;
  trust_tier: number;
  attestations: Attestation[];
  /**
   * @minItems 1
   */
  nodes: [DagNode, ...DagNode[]];
  edges: DagEdge[];
}
export interface Attestation {
  signer_uri: string;
  key_id: string;
  algorithm: "Ed25519" | "ES256" | "PS256";
  signature_base64url: string;
  payload_hash_sha256: string;
  signed_at: string;
}
export interface IngredientNode {
  node_id: string;
  type: "INGREDIENT";
  concept_uri: string;
  quantity: number;
  si_unit: SiUnit;
}
export interface ProcessNode {
  node_id: string;
  type: "PROCESS";
  hardware_capability: HardwareCapability;
  operation: "CUT" | "MIX" | "HEAT" | "COOK" | "COOL" | "CHILL" | "FREEZE" | "HOLD" | "BLEND" | "PORTION";
  duration_seconds?: number;
  target_temp_c?: number;
}
export interface SubRecipeNode {
  node_id: string;
  type: "SUB_RECIPE";
  recipe_uri: string;
  recipe_version: string;
  recipe_content_hash_sha256: string;
  servings: number;
}
export interface ConsumptionNode {
  node_id: string;
  type: "CONSUMPTION";
  servings: number;
  service_mode: "IMMEDIATE" | "CHILL_AND_REHEAT" | "HOLD_AND_SERVE";
}
export interface PrecedesEdge {
  from_node_id: string;
  to_node_id: string;
  type: "PRECEDES";
}
export interface WindowEdge {
  from_node_id: string;
  to_node_id: string;
  type: "WINDOW";
  min_delay_seconds: number;
  max_delay_seconds: number;
}
export interface SubstituteEdge {
  from_node_id: string;
  to_node_id: string;
  type: "SUBSTITUTE";
  quantity_multiplier: number;
}
