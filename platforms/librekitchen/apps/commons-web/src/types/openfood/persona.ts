// Generated from the JSON Schema. Run make codegen to update.

export type PersonaV1 = FoodPersona | ScopedConstraintTokenPayload;
export type Allergen =
  | "milk"
  | "eggs"
  | "fish"
  | "crustacean_shellfish"
  | "tree_nuts"
  | "peanuts"
  | "wheat"
  | "soybeans"
  | "sesame"
  | "gluten"
  | "sulfites"
  | "mustard"
  | "celery"
  | "lupin"
  | "molluscs";
export type Nutrient =
  | "calories"
  | "protein_g"
  | "carbs_g"
  | "fat_g"
  | "fiber_g"
  | "sodium_mg"
  | "sugars_g"
  | "added_sugars_g"
  | "saturated_fat_g"
  | "potassium_mg"
  | "phosphorus_mg"
  | "calcium_mg"
  | "iron_mg"
  | "vitamin_d_mcg"
  | "vitamin_k_mcg";
export type CulturalLaw = "HALAL" | "KOSHER" | "JAIN" | "HINDU_VEGETARIAN";
export type ReheatCapability = "OVEN" | "MICROWAVE" | "STOVETOP" | "STEAM" | "HOT_WATER_BATH" | "NONE";
export type FhirNutritionOrderRef = string;
export type AdditiveCode = string;

export interface FoodPersona {
  type: "FOOD_PERSONA";
  persona_id: string;
  allergies: PersonaAllergy[];
  drug_nutrient_flags: DrugNutrientFlag[];
  iddsi?: Iddsi;
  linked_diet_uris: string[];
  flourishing_goals: FlourishingGoal[];
  cultural_laws: CulturalLaw[];
  reheat_equipment: ReheatCapability[];
  fhir_nutrition_order_refs?: FhirNutritionOrderRef[];
}
export interface PersonaAllergy {
  allergen: Allergen;
  cross_contact_zero: boolean;
}
export interface DrugNutrientFlag {
  medication_code: string;
  nutrient: Nutrient;
  action: "LIMIT" | "AVOID" | "REVIEW" | "KEEP_CONSISTENT";
}
export interface Iddsi {
  food_level?: number | "regular_easy_to_chew";
  drink_level?: number;
}
export interface FlourishingGoal {
  goal: "PLANT_DIVERSITY" | "FIBER" | "GLYCEMIC_BALANCE" | "PROTEIN_ADEQUACY";
  target?: number;
}
export interface ScopedConstraintTokenPayload {
  type: "SCOPED_CONSTRAINT_TOKEN";
  per_meal_nutrient_envelope?: NutrientEnvelope;
  daily_nutrient_envelope?: NutrientEnvelope;
  allergen_exclusions: PersonaAllergy[];
  additive_exclusions: AdditiveCode[];
  iddsi?: Iddsi;
  cultural_laws: CulturalLaw[];
  reheat_capability: ReheatCapability[];
  conflicts: ConstraintConflict[];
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
export interface ConstraintConflict {
  dimension: "NUTRIENT" | "ALLERGEN" | "ADDITIVE" | "IDDSI" | "CULTURAL_LAW" | "REHEAT";
  resolution: "UNRESOLVED" | "MOST_RESTRICTIVE" | "REVIEW_REQUIRED";
  nutrient?: Nutrient;
  allergen?: Allergen;
}
