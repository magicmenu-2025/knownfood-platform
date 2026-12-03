// Generated from the JSON Schema. Run make codegen to update.

export type OfferChannel = "BROADLINE_WHOLESALE" | "LOCAL_PRODUCER_LOT" | "RETAIL_SINGLE_UNIT";
export type SiUnit = "g" | "ml" | "each";
export type AllergenState = "CONTAINS" | "MAY_CONTAIN" | "FREE_FROM" | "UNKNOWN";

export interface SupplierOfferV1 {
  offer_id: string;
  channel_type: OfferChannel;
  product_sku_uri: string;
  ingredient_concept_uri: string;
  seller: Seller;
  fulfillment_carrier: FulfillmentCarrier;
  pack_spec: PackSpec;
  pricing: OfferPricing;
  availability: Availability;
  safety_and_quality: SafetyAndQuality;
  traceability_preview?: TraceabilityPreview;
}
export interface Seller {
  seller_id: string;
  seller_type: "DISTRIBUTOR" | "PRODUCER" | "RETAILER";
  dfc_enterprise_uri?: string;
  gln?: string;
  certifications?: Certification[];
}
export interface Certification {
  code: string;
  issuer: string;
  certificate_uri?: string;
  expires_on?: string;
}
export interface FulfillmentCarrier {
  fulfillment_carrier_id: string;
  fulfillment_mode: "DELIVERY" | "PICKUP" | "SHIPMENT";
  cold_chain_capability: "AMBIENT" | "REFRIGERATED" | "FROZEN" | "MULTI_TEMPERATURE";
  delivery_fee_cents: number;
  beckn_fulfillment_id?: string;
}
export interface PackSpec {
  si_unit: SiUnit;
  quantity_per_unit: number;
  moq_units: number;
}
export interface OfferPricing {
  currency: "USD";
  unit_price_cents: number;
  normalized_price_per_si_unit_cents: number;
}
export interface Availability {
  lead_time_minutes: number;
  available_units: number;
  geo: ServiceArea;
  available_from?: string;
  available_until?: string;
}
export interface ServiceArea {
  country_code: string;
  /**
   * @minItems 1
   */
  region_codes?: [string, ...string[]];
  /**
   * @minItems 1
   */
  postal_code_prefixes?: [string, ...string[]];
}
export interface SafetyAndQuality {
  allergen_states: AllergenStates;
  verification_tier: number;
  storage_temperature_max_c?: number;
  certifications?: Certification[];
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
export interface TraceabilityPreview {
  traceability_lot_code: string;
  tlc_source_uri: string;
  harvested_on?: string;
}
