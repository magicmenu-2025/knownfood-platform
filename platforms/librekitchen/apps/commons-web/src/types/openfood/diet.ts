// Generated from the JSON Schema. Run make codegen to update.

export type DietType = "CLINICAL_REMEDIATION" | "PROACTIVE_FLOURISHING";
export type EvidenceGrade = "CLINICAL_GUIDELINE" | "RCT_META" | "OBSERVATIONAL" | "COMMUNITY_N1";

export interface DietProtocolV1 {
  diet_uri: string;
  name: string;
  type: DietType;
  trust_tier: number;
  evidence_grade: EvidenceGrade;
  citations: Citation[];
  attestations: Attestation[];
  per_meal_nutrient_envelope: NutrientEnvelope;
  daily_nutrient_envelope: NutrientEnvelope;
  banned_additives: string[];
  upf_rule?: UpfRule;
  plant_diversity_rule?: PlantDiversityRule;
  glycemic_load_rule?: GlycemicLoadRule;
  fhir_mappings: FhirMappings;
}
export interface Citation {
  title: string;
  uri: string;
  doi?: string;
}
export interface Attestation {
  signer_uri: string;
  key_id: string;
  algorithm: "Ed25519" | "ES256" | "PS256";
  signature_base64url: string;
  payload_hash_sha256: string;
  signed_at: string;
}
export interface NutrientEnvelope {
  calories?: NutrientLimit;
  protein_g?: NutrientLimit;
  carbs_g?: NutrientLimit;
  fat_g?: NutrientLimit;
  fiber_g?: NutrientLimit;
  sodium_mg?: NutrientLimit;
  sugars_g?: NutrientLimit;
  added_sugars_g?: NutrientLimit;
  saturated_fat_g?: NutrientLimit;
  potassium_mg?: NutrientLimit;
  phosphorus_mg?: NutrientLimit;
  calcium_mg?: NutrientLimit;
  iron_mg?: NutrientLimit;
  vitamin_d_mcg?: NutrientLimit;
  vitamin_k_mcg?: NutrientLimit;
}
export interface NutrientLimit {
  minimum?: number;
  maximum?: number;
}
export interface UpfRule {
  max_nova_group: number;
  max_daily_energy_percent?: number;
}
export interface PlantDiversityRule {
  min_distinct_species_per_week: number;
}
export interface GlycemicLoadRule {
  max_per_meal?: number;
  max_daily?: number;
}
export interface FhirMappings {
  fhir_version: "4.0.1";
  /**
   * @minItems 1
   */
  to_fhir_r4: [FhirMapping, ...FhirMapping[]];
  /**
   * @minItems 1
   */
  from_fhir_r4: [FhirMapping, ...FhirMapping[]];
}
export interface FhirMapping {
  resource_type: "NutritionOrder";
  fhir_path: string;
  protocol_path: string;
  unit_ucum?: string;
  code_system_uri?: string;
  code?: string;
}
