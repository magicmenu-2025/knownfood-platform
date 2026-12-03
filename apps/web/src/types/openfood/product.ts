// Generated from the JSON Schema. Run make codegen to update.

export type ProductV1 = IngredientConcept | ProductSku;
export type SiUnit = "g" | "ml" | "each";
export type AllergenState = "CONTAINS" | "MAY_CONTAIN" | "FREE_FROM" | "UNKNOWN";
export type CulturalLaw = "HALAL" | "KOSHER" | "JAIN" | "HINDU_VEGETARIAN";

export interface IngredientConcept {
  type: "INGREDIENT_CONCEPT";
  concept_uri: string;
  name: string;
  foodon_iri: string;
  usda_fdc_id: number;
  si_base_unit: SiUnit;
  density_g_per_ml: number | null;
  botanical_plant_species_id: string | null;
  is_fsma_204_ftl_covered: boolean;
  intrinsic_allergens: AllergenStates;
  nutrition_per_100g: NutritionPer100G;
}
export interface AllergenStates {
  milk?: AllergenState;
  eggs?: AllergenState;
  fish?: AllergenState;
  crustacean_shellfish?: AllergenState;
  tree_nuts?: AllergenState;
  peanuts?: AllergenState;
  wheat?: AllergenState;
  soybeans?: AllergenState;
  sesame?: AllergenState;
  gluten?: AllergenState;
  sulfites?: AllergenState;
  mustard?: AllergenState;
  celery?: AllergenState;
  lupin?: AllergenState;
  molluscs?: AllergenState;
}
export interface NutritionPer100G {
  calories?: number;
  protein_g?: number;
  carbs_g?: number;
  fat_g?: number;
  fiber_g?: number;
  sodium_mg?: number;
  sugars_g?: number;
  added_sugars_g?: number;
  saturated_fat_g?: number;
  potassium_mg?: number;
  phosphorus_mg?: number;
  calcium_mg?: number;
  iron_mg?: number;
  vitamin_d_mcg?: number;
  vitamin_k_mcg?: number;
}
export interface ProductSku {
  type: "PRODUCT_SKU";
  sku_uri: string;
  name: string;
  ingredient_concept_uri: string;
  gtin?: string;
  gs1_digital_link?: string;
  dfc_enterprise_uri: string;
  allergens: AllergenStates;
  verification_tier: number;
  present_additives: string[];
  upf_score: number;
  certifications: Certification[];
  dietary_laws: CulturalLaw[];
  source_doc_sha256: string;
}
export interface Certification {
  code: string;
  issuer: string;
  certificate_uri?: string;
  expires_on?: string;
}
