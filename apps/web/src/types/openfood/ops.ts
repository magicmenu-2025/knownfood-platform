// Generated from the JSON Schema. Run make codegen to update.

export type KitchenOpsV1 = KitchenTwin | RunGraph | TelemetryEvent | ComplianceAssertion;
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
export type TelemetryMetric = "TEMPERATURE" | "DURATION" | "MASS" | "VOLUME" | "COUNT";

export interface KitchenTwin {
  type: "KITCHEN_TWIN";
  kitchen_twin_id: string;
  name: string;
  time_zone: string;
  /**
   * @minItems 1
   */
  stations: [Station, ...Station[]];
}
export interface Station {
  station_id: string;
  /**
   * @minItems 1
   */
  capabilities: [HardwareCapability, ...HardwareCapability[]];
  capacity: number;
}
export interface RunGraph {
  type: "RUN_GRAPH";
  run_graph_id: string;
  kitchen_twin_id: string;
  recipe_uri: string;
  recipe_revision_id: string;
  created_at: string;
  status: "PLANNED" | "RUNNING" | "COMPLETED" | "FAILED" | "CANCELLED";
  assignments: NodeAssignment[];
}
export interface NodeAssignment {
  node_id: string;
  station_id: string;
  planned_start: string;
  planned_end: string;
}
export interface TelemetryEvent {
  type: "TELEMETRY_EVENT";
  telemetry_event_id: string;
  run_graph_id: string;
  node_id: string;
  station_id: string;
  observed_at: string;
  metric: TelemetryMetric;
  value: number;
  unit: "Cel" | "s" | "g" | "mL" | "1";
}
export interface ComplianceAssertion {
  type: "COMPLIANCE_ASSERTION";
  assertion_id: string;
  run_graph_id: string;
  asserted_at: string;
  rule_uri: string;
  node_id: string;
  status: "PASS" | "FAIL" | "INDETERMINATE";
  /**
   * @minItems 1
   */
  telemetry_event_ids: [string, ...string[]];
  proof_hash_sha256: string;
}
